import os, json, unittest, sys
from unittest.mock import patch
from pathlib import Path
from fastapi.testclient import TestClient
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server

class TestPaper(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(server.app)
    def test_samples(self):
        for suffix in ("pdf","docx","txt"):
            with self.subTest(suffix=suffix), patch.object(server,"configured",return_value=False):
                f=ROOT/"examples"/("数学示例试卷."+suffix)
                r=self.client.post("/api/import",files={"file":(f.name,f.read_bytes(),"application/octet-stream")})
                self.assertEqual(r.status_code,200,r.text)
                data=r.json()
                self.assertEqual([q["number"] for q in data["questions"]],["1","2","3","4","5"])
                self.assertTrue(all(q["status"]=="verified" for q in data["questions"]))
    def test_arbitrary_text_offline(self):
        with patch.object(server,"configured",return_value=False):
            r=self.client.post("/api/import",files={"file":("custom.txt","1. 求 2+3。\n2. 求 x+1=0 的解。".encode(),"text/plain")})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual([q["status"] for q in r.json()["questions"]],["pending","pending"])
            self.assertIn("未配置",r.json()["warnings"][0])
    def test_mock_model_import(self):
        out={"questions":[{"id":"1","title":"圆","steps":["半径为5"],"answer":"5","hint":"读题","widget":{"type":"circle_chord","params":{"r":5,"k":3}}}]}
        with patch.object(server,"configured",return_value=True),patch.object(server,"call_model",return_value=json.dumps(out)):
            r=self.client.post("/api/import",files={"file":("custom.txt","1. 圆 x^2+y^2=25，y=3 的弦长。\n2. 其他题。".encode(),"text/plain")})
            self.assertEqual(r.status_code,200,r.text)
            q=r.json()["questions"]
            self.assertEqual(q[0]["status"],"ai_unverified")
            self.assertEqual(q[0]["widget"]["type"],"circle_chord")
            self.assertEqual(q[1]["status"],"pending")
            self.assertIn("圆 x^2",q[0]["prompt"])
    def test_widget_rejection(self):
        for widget in [
            {"type":"script","params":{}},
            {"type":"ellipse","params":{"a":4,"b":5}},
            {"type":"circle_chord","params":{"r":5,"k":6}},
            {"type":"binomial","params":{"n":3,"p":0.5,"k":5}},
            {"type":"quadratic","params":{"a":0,"b":4,"c":1,"x":2}},
            {"type":"ellipse","params":{"a":True,"b":.5}},
        ]:self.assertIsNone(server.validate_widget(widget))
    def test_mock_chat(self):
        with patch.object(server,"configured",return_value=True),patch.object(server,"call_model",return_value="先用椭圆定义。"):
            r=self.client.post("/api/chat",json={"question":{"id":"1","prompt":"椭圆题"},"message":"如何证明？","history":[]})
            self.assertEqual(r.json()["answer"],"先用椭圆定义。")
    def test_offline_chat(self):
        with patch.object(server,"configured",return_value=False):
            r=self.client.post("/api/chat",json={"question":{"id":"1"},"message":"为什么？"})
            self.assertEqual(r.status_code,400)
    def test_strict_recognition(self):
        q=server.sample_data()["questions"][1]
        different=server.base_question("2",q["prompt"].replace("−4x","+4x"))
        self.assertEqual(server.recognize_sample([different])[0]["status"],"pending")

if __name__=="__main__":unittest.main()
