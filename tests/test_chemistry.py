import os,json,unittest,sys
from unittest.mock import patch
from pathlib import Path
from fastapi.testclient import TestClient
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import server

class TestChemistry(unittest.TestCase):
    def setUp(self):self.client=TestClient(server.app)
    def test_examples(self):
        for suffix in ("pdf","docx","txt"):
            with self.subTest(suffix=suffix),patch.object(server,"configured",return_value=False):
                f=ROOT/"examples"/("化学示例试卷."+suffix)
                r=self.client.post("/api/import",files={"file":(f.name,f.read_bytes(),"application/octet-stream")},data={"subject":"chemistry"})
                self.assertEqual(r.status_code,200,r.text)
                data=r.json()
                self.assertEqual(data["subject"],"chemistry")
                self.assertEqual([q["number"] for q in data["questions"]],list("1234567"))
                self.assertTrue(all(q["status"]=="verified" for q in data["questions"]))
                self.assertEqual(set(q["widget"]["type"] for q in data["questions"]),server.CHEM_TYPES)
    def test_subject_separation(self):
        q=server.sample_data("chemistry")["questions"][0]
        self.assertIsNone(server.validate_widget(q["widget"],"math"))
        self.assertIsNone(server.validate_widget({"type":"ellipse","params":{"a":5,"b":4}},"chemistry"))
        self.assertEqual(self.client.get("/api/example?subject=wrong").status_code,400)
    def test_reject_bad_params(self):
        for w in [
            {"type":"molecule","params":{"species":1.2}},
            {"type":"titration","params":{"acid_ml":0,"acid_m":.1,"base_m":.1}},
            {"type":"kinetics_data","params":{"c0":2,"ratio":1,"intervals":3}},
            {"type":"separation_flow","params":{"scenario":1}},
            {"type":"functional_group","params":{"species":7}},
            {"type":"equilibrium","params":{"total":1,"k":-4}},
        ]:self.assertIsNone(server.validate_widget(w,"chemistry"))
    def test_chem_model_output(self):
        raw={"questions":[{"id":"1","title":"平衡","steps":["按比值计算。"],"answer":"A和B的比例","widget":{"type":"equilibrium","params":{"total":1,"k":4}}}]}
        with patch.object(server,"configured",return_value=True),patch.object(server,"call_model",return_value=json.dumps(raw)) as model:
            r=self.client.post("/api/import",files={"file":("custom.txt","1. 某假想 A ⇌ B，平衡常数为4。".encode(),"text/plain")},data={"subject":"chemistry"})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["questions"][0]["widget"]["type"],"equilibrium")
            self.assertEqual(r.json()["questions"][0]["status"],"ai_unverified")
            self.assertIn("高中化学",model.call_args.args[0][0]["content"])
    def test_chat_subject(self):
        with patch.object(server,"configured",return_value=True),patch.object(server,"call_model",return_value="按守恒解释。") as model:
            r=self.client.post("/api/chat",json={"subject":"chemistry","question":{"prompt":"原子守恒"},"message":"为什么？"})
            self.assertEqual(r.status_code,200)
            self.assertIn("高中化学",model.call_args.args[0][0]["content"])
if __name__=="__main__":unittest.main()
