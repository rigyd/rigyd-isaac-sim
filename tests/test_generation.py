"""Exercise extension HTTP submission, workflow handoff, and USD extraction without Kit."""

import asyncio
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import threading
import types
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "exts" / "rigyd.simready"))
from rigyd.simready.api_client import RigydClient, RigydError

# Only the Kit UI shell and stage insertion are replaced. HTTP and ZIP handling are real.
omni = types.ModuleType("omni")
omni.ui = types.ModuleType("omni.ui")
omni.ui.Window = object
omni.kit = types.ModuleType("omni.kit")
omni.kit.async_engine = types.ModuleType("omni.kit.async_engine")
with patch.dict(sys.modules, {
    "omni": omni, "omni.ui": omni.ui, "omni.kit": omni.kit,
    "omni.kit.async_engine": omni.kit.async_engine,
    "rigyd.simready.settings": types.ModuleType("rigyd.simready.settings"),
}):
    from rigyd.simready import panel


class Window(panel.RigydWindow):
    def __init__(self, client):
        self.client = client
        self.statuses = []
        self.progress = []

    def _client(self):
        return self.client

    def _set_status(self, text):
        self.statuses.append(text)

    def _set_progress(self, value):
        self.progress.append(value)

    async def _refresh_account(self):
        pass


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.requests = []
        self.workflow = {"status": "running", "stage": "prototype_generation", "progress": 45}
        self.job_status = "completed"
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as zf:
            zf.writestr("usd/chair/chair.usd", "#usda 1.0\n")
            zf.writestr("usd/chair/payloads/chair_meshes.usd", "#usda 1.0\n")
            zf.writestr("usd/chair/textures/color.png", b"texture")
        package = archive.getvalue()
        test = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                test.requests.append(("POST", self.path, self.headers, body))
                if self.path == "/api/compositions/generate":
                    self.reply({"id": "composition-1", "workflow": test.workflow})
                elif self.path == "/api/conversions":
                    self.reply({"id": "conversion-1"})
                else:
                    self.send_error(405)

            def do_GET(self):
                test.requests.append(("GET", self.path, self.headers, b""))
                if self.path == "/api/compositions/composition-1":
                    self.reply({"id": "composition-1", "workflow": test.workflow,
                                "conversion_job_id": "conversion-1"})
                elif self.path == "/api/conversions/pricing":
                    self.reply({})
                elif self.path == "/api/conversions/conversion-1":
                    self.reply({"id": "conversion-1", "status": test.job_status,
                                "progress": 100, "error": "Conversion rejected"})
                elif self.path == "/api/conversions/conversion-1/result?format=usd":
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(package)
                else:
                    self.send_error(404)

            def reply(self, data):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"data": data}).encode())

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)
        self.client = RigydClient(f"http://127.0.0.1:{self.server.server_port}/api", "test-key")
        self.window = Window(self.client)
        self.addCleanup(patch.stopall)
        patch.object(panel, "_POLL_INTERVAL_S", 0).start()
        patch.object(panel.tempfile, "gettempdir", return_value=self.tmp.name).start()
        self.load = patch.object(panel.loader, "add_usd_to_stage", return_value="/World/chair").start()

    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def track(self, composition):
        asyncio.run(self.window._track_composition_and_load(self.client, composition, "chair"))

    def assert_loaded(self):
        usd = Path(self.load.call_args.args[0])
        self.assertEqual(usd.name, "chair.usd")
        self.assertTrue((usd.parent / "payloads/chair_meshes.usd").exists())
        self.assertTrue((usd.parent / "textures/color.png").exists())
        self.assertEqual(self.window.statuses[-1], "Loaded at /World/chair")
        self.assertEqual([request[1] for request in self.requests[1:]], [
            "/api/compositions/composition-1", "/api/conversions/conversion-1",
            "/api/conversions/conversion-1/result?format=usd",
        ])

    def test_text_to_loaded_usd(self):
        self.track(self.client.generate_from_prompt("wooden chair", "move the chair"))
        payload = json.loads(self.requests[0][3])
        self.assertEqual(payload, {"prompt": "wooden chair", "robot_task": "move the chair",
                                   "auto_submit": True})
        self.assert_loaded()

    def test_one_and_four_images_to_loaded_usd(self):
        for count in (1, 4):
            with self.subTest(count=count):
                self.requests.clear()
                paths = []
                for index in range(count):
                    path = Path(self.tmp.name) / f"view{index}.png"
                    path.write_bytes(f"image{index}".encode())
                    paths.append(str(path))
                self.track(self.client.generate_from_images(paths, "chair", "grasp the chair"))
                headers, body = self.requests[0][2:]
                message = BytesParser(policy=default).parsebytes(
                    f"Content-Type: {headers['Content-Type']}\r\n\r\n".encode() + body)
                parts = list(message.iter_parts())
                fields = {p.get_param("name", header="content-disposition"): p.get_payload(decode=True)
                          for p in parts if not p.get_filename()}
                self.assertEqual(fields, {"prompt": b"chair", "robot_task": b"grasp the chair",
                                          "auto_submit": b"true"})
                images = [p for p in parts if p.get_filename()]
                self.assertEqual([p.get_param("name", header="content-disposition") for p in images],
                                 ["images[]"] * count)
                self.assertEqual([p.get_payload(decode=True) for p in images],
                                 [f"image{i}".encode() for i in range(count)])
                self.assert_loaded()

    def test_partial_views_rejected_before_upload(self):
        for count in (0, 2, 3, 5):
            with self.assertRaises(RigydError):
                self.client.generate_from_images(["missing.png"] * count, "chair", "grasp")
        self.assertEqual(self.requests, [])

    def test_image_button_submits_description_and_task(self):
        path = Path(self.tmp.name) / "chair.png"
        path.write_bytes(b"image")
        self.window._image_paths = [str(path)]
        self.window._image_prompt_model = types.SimpleNamespace(get_value_as_string=lambda: "chair")
        self.window._robot_task_model = types.SimpleNamespace(get_value_as_string=lambda: "grasp")
        asyncio.run(self.window._generate_images())
        self.assert_loaded()

    def test_missing_task_prevents_submission(self):
        self.window._prompt_model = types.SimpleNamespace(get_value_as_string=lambda: "chair")
        self.window._robot_task_model = types.SimpleNamespace(get_value_as_string=lambda: "")
        asyncio.run(self.window._generate_prompt())
        self.assertEqual(self.window.statuses[-1], "Enter the robotic task first.")
        self.assertEqual(self.requests, [])

    def test_generation_failure_and_cancellation_stop_loading(self):
        for status in ("failed", "cancelled"):
            self.workflow = {"status": status, "error": "Generation rejected"}
            with self.assertRaisesRegex(RigydError, "Generation rejected"):
                self.track(self.client.generate_from_prompt("chair", "grasp"))
        self.load.assert_not_called()

    def test_ready_without_conversion_does_not_download_composition_id(self):
        with self.assertRaisesRegex(RigydError, "without an automatic"):
            self.track({"id": "composition-1", "workflow": {"status": "ready"}})
        self.assertEqual(self.requests, [])

    def test_generation_timeout(self):
        with patch.object(panel, "_POLL_TIMEOUT_S", 0):
            with self.assertRaisesRegex(RigydError, "Timed out"):
                self.track({"id": "composition-1"})
        self.load.assert_not_called()

    def test_conversion_failure_does_not_load(self):
        self.job_status = "failed"
        self.track(self.client.generate_from_prompt("chair", "grasp"))
        self.assertIn("Conversion rejected", self.window.statuses[-1])
        self.load.assert_not_called()

    def test_file_conversion_still_loads_usd(self):
        path = Path(self.tmp.name) / "chair.glb"
        path.write_bytes(b"model")
        self.window._file_model = types.SimpleNamespace(get_value_as_string=lambda: str(path))
        asyncio.run(self.window._import_file())
        self.assertEqual(self.requests[0][1], "/api/conversions")
        body = self.requests[0][3]
        self.assertIn(b'name="file"; filename="chair.glb"', body)
        self.assertEqual(body.count(b"Content-Disposition"), 1)  # the file and no other field
        self.assertNotIn("/api/compositions/composition-1", [r[1] for r in self.requests])
        self.load.assert_called_once()

    def test_image_smoke_script_against_http_api(self):
        path = Path(self.tmp.name) / "chair.png"
        path.write_bytes(b"image")
        result = subprocess.run([
            sys.executable, str(Path(__file__).resolve().parents[1] / "scripts/smoke_test.py"),
            "--images", str(path), "--prompt", "chair", "--task", "grasp",
        ], env={**os.environ, "RIGYD_API_KEY": "test-key", "RIGYD_BASE_URL": self.client.base_url,
                "TMPDIR": self.tmp.name}, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK — USD ready at:", result.stdout)
        self.assertNotIn("/api/conversions/composition-1", [r[1] for r in self.requests])


if __name__ == "__main__":
    unittest.main()
