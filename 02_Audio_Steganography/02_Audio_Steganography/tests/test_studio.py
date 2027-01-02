"""HTTP integration checks using only files inside the current project."""
import base64
import json
from pathlib import Path
import sys
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio import serve

SETTINGS = json.loads((ROOT / "web/project.js").read_text(encoding="utf-8")
                      .removeprefix("const PROJECT = ").strip().removesuffix(";"))


class StudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = serve()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/"
        cls.thread = threading.Thread(target=cls.server.serve_forever, args=(.025,), daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def post(self, data, origin=None):
        req = Request(self.url + "api/run", json.dumps(data).encode(),
                      {"Content-Type": "application/json", "Origin": origin or self.url[:-1]})
        with urlopen(req, timeout=35) as response:
            return json.load(response)

    def test_interface_assets(self):
        for filename in ("", "web/styles.css", "web/mark.svg", "web/app.js", "web/project.js"):
            with urlopen(self.url + filename) as result:
                self.assertGreater(len(result.read()), 30)
                self.assertEqual(result.headers["Cache-Control"], "no-store")

    def test_request_boundaries(self):
        with self.assertRaises(HTTPError) as exc:
            self.post({}, "https://unrelated.example")
        self.assertEqual(exc.exception.code, 403)
        with self.assertRaises(HTTPError) as exc:
            urlopen(self.url + "src/engine.py")
        self.assertEqual(exc.exception.code, 404)
        with self.assertRaises(HTTPError) as exc:
            self.post({"dataset": "../assets"})
        self.assertEqual(exc.exception.code, 400)

    def test_both_datasets(self):
        for i, dataset in enumerate(("example", "practice")):
            data = SETTINGS["demos"][i]
            options = {"dataset": dataset}
            kind = SETTINGS["kind"]
            if kind == "stego":
                out = self.post(options)
                result = self.post(dict(action="read", files=[out["data"]]))
                self.assertEqual(result["report"], data["text"])
                self.assertEqual(self.post(dict(options, action="read"))["report"], data["text"])
            elif kind == "seal":
                options["passphrase"] = "test-only example 172"
                out = self.post(options)
                restored = self.post(dict(options, action="decrypt", files=[out["data"]]))
                original = ROOT / ("assets" if i else "test_data") / SETTINGS["names"][0]
                self.assertEqual(base64.b64decode(restored["data"]), original.read_bytes())
                with self.assertRaises(HTTPError):
                    self.post(dict(action="decrypt", files=[out["data"]], passphrase="wrong example 173"))
            else:
                if kind == "table":
                    options["table"] = data["table"]
                if kind == "note":
                    options["text"] = data["text"]
                self.assertEqual(self.post(options)["report"], data["report"])

    def test_custom_request(self):
        code = SETTINGS["id"]
        if code == "0203":
            note = "New note • नमस्ते\n42"
            for mode in ("1", "2", "3"):
                request = {"mode": mode, "text": note, "files": SETTINGS["demos"][1]["media"]}
                if mode == "3":
                    request["passphrase"] = "example phrase 123"
                output = self.post(request)
                decoding = dict(action="read", files=[output["data"]],
                                passphrase=request.get("passphrase", ""))
                self.assertEqual(self.post(decoding)["report"], note)
                if mode == "3":
                    with self.assertRaises(HTTPError):
                        self.post(dict(decoding, passphrase="other example 123"))
        elif code == "0303":
            policy = "zone\tprotocol\tport\trule\nguest\ttcp\t443\tguest-demo\n"
            self.assertIn("allow\tguest-demo", self.post({"policy": policy})["report"])
        elif code == "0307":
            self.assertNotIn("\twithin", self.post({"budget": "0"})["report"])
        elif SETTINGS["kind"] == "table":
            with self.assertRaises(HTTPError):
                self.post({"table": "wrong_field\nabc\n"})
        else:
            with self.assertRaises(HTTPError):
                self.post({"files": ["invalid base64!!"]})


if __name__ == "__main__":
    unittest.main()
