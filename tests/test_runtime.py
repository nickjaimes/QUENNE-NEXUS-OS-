"""Unprivileged loopback smoke tests; no Ollama or hardware required."""
import importlib.util
import json
import threading
import unittest
import urllib.request
import urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer

spec = importlib.util.spec_from_file_location("nexus_runtime", Path(__file__).resolve().parents[1] / "server.py")
runtime = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runtime)

class RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), runtime.Handler)
        cls.host = f"127.0.0.1:{cls.server.server_port}"
        cls.url = "http://" + cls.host
        runtime.ALLOWED_HOSTS = {cls.host}
        runtime.ALLOWED_ORIGINS = {cls.url}
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_telemetry(self):
        with urllib.request.urlopen(self.url + "/api/status") as response:
            data = json.load(response)
        self.assertEqual(data["runtime"], "nexus-local")
        self.assertIn("cpus", data)
        self.assertIn("memory_gib", data)

    def test_foreign_origin_rejected(self):
        req = urllib.request.Request(self.url + "/api/status", headers={"Origin": "https://example.invalid"})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req)
        self.assertEqual(error.exception.code, 403)

    def test_post_without_origin_rejected(self):
        req = urllib.request.Request(self.url + "/api/chat", data=b"{}", headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req)
        self.assertEqual(error.exception.code, 403)

    def test_invalid_prompt_rejected(self):
        req = urllib.request.Request(self.url + "/api/chat", data=b'{"model":"demo","prompt":""}', headers={"Content-Type":"application/json","Origin":self.url})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req)
        self.assertEqual(error.exception.code, 400)

    def test_console(self):
        with urllib.request.urlopen(self.url + "/") as response:
            self.assertIn(b"QUENNE NEXUS OS", response.read())

if __name__ == "__main__":
    unittest.main()
