"""Regression tests using only synthetic papers and local provider responses."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import fitz
from fastapi.testclient import TestClient
import server


def pdf(*lines):
    with fitz.open() as doc:
        for line in lines:
            doc.new_page(width=120, height=150).insert_text((10, 30), line)
        return doc.tobytes()


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(server.app, raise_server_exceptions=False)
        config = dict(provider="server", base="http://localhost", key="", model="mock", vision=True)
        config_patch = patch.object(server.providers, "config", return_value=config)
        config_patch.start()
        self.addCleanup(config_patch.stop)
        opener_patch = patch.object(server.urllib.request, "build_opener")
        opener = opener_patch.start()
        self.addCleanup(opener_patch.stop)
        self.open = opener.return_value.open

    def upload(self, data, name="exam.txt", **fields):
        return self.client.post("/api/import", files={"file": (name, data)}, data=fields)

    def test_certain(self):
        for a, b in [("1", "0"), ("1.0", "1"), ("1.000000", "0.123456")]:
            q = self.upload(f"1. 已知P(A)={a}，P(A∩B)={b}，求P(B)。").json()["questions"][0]
            self.assertEqual((q["status"], q["answer"]), ("verified", b))
        self.open.assert_not_called()

    def test_not_certain(self):
        for a, b in [("0", "0"), ("0.999999", "0.123456"), ("0.1", "0.2")]:
            q = self.upload(f"1. 已知P(A)={a}，P(A∩B)={b}，求P(B)。").json()["questions"][0]
            self.assertEqual(q["status"], "insufficient")
        self.open.assert_not_called()

    def test_response(self):
        for body in [[], {}, {"choices": []}, {"choices": None}, {"choices": [None]},
                     {"choices": [{"message": []}]}, {"choices": [{"message": {"content": " "}}]}]:
            with self.subTest(body=body):
                self.open.return_value.__enter__.return_value.read.return_value = json.dumps(body).encode()
                chat = self.client.post("/api/chat", json={"question": {}, "message": "test"})
                self.assertEqual(chat.status_code, 400)
                self.assertIn("模型", chat.json()["detail"])
                paper = self.upload("1. 求2+3的值。").json()
                self.assertEqual(paper["questions"][0]["prompt"], "求2+3的值。")
                self.assertIn("模型", str(paper["warnings"]))

    def test_short_pdf(self):
        data = pdf("1. 2+2=?", "2", "2. 3+3=?")
        result = self.upload(data, "test.pdf").json()
        self.assertEqual([q["prompt"] for q in result["questions"]], ["2+2=?", "3+3=?"])
        self.assertIn("第 2 页", str(result["warnings"]))

    def test_stop(self):
        for code in (401, 402, 403, 429):
            self.open.reset_mock()
            self.open.side_effect = HTTPError("", code, "", {}, None)
            paper = self.upload("\n".join(f"{i}. 求{i}+2的值。" for i in range(1, 12))).json()
            self.assertEqual(self.open.call_count, 1)
            self.assertEqual(len(paper["questions"]), 11)
            self.assertIn("6–11", str(paper["warnings"]))

    def test_vision(self):
        item = dict(id="1", start_view=1, source_views=[1], prompt="test")
        content = json.dumps({"questions": [item]})
        body = {"choices": [{"message": {"content": content}}]}
        self.open.return_value.__enter__.return_value.read.side_effect = [
            json.dumps(body).encode(), HTTPError("", 429, "", {}, None)]
        paper = self.upload(pdf(*["x"]*10), "test.pdf", use_vision=True, page_range="2-10").json()
        self.assertEqual(paper["failed_ranges"], [[5, 8]])
        self.assertEqual(paper["unattempted_ranges"], [[9, 9]])
        self.assertIn("第 10 页", str(paper["warnings"]))
        self.assertEqual(self.open.call_count, 2)

    def test_split_page(self):
        with fitz.open() as doc:
            for _ in range(7):
                doc.new_page(width=100, height=120)
            doc.new_page(width=100, height=300)
            data = doc.tobytes()
        self.open.side_effect = HTTPError("", 429, "", {}, None)
        result = self.upload(data, "test.pdf", use_vision=True)
        self.assertEqual(result.status_code, 400)
        self.assertIn("第 8 页 · 分段 2", result.json()["detail"])
        self.assertEqual(self.open.call_count, 1)
