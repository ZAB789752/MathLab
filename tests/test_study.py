import unittest
from pathlib import Path
import server


class StudyTest(unittest.TestCase):
    def test_import(self):
        questions = server.split_questions((Path(__file__).parents[1]/"examples/study.txt").read_text())
        pending, original, missing = server.recognize_sample(questions)
        self.assertEqual(pending["status"], "pending")
        self.assertEqual(original["prompt"], questions[1]["prompt"])
        self.assertEqual(original["answer"], "0.4")
        self.assertEqual(original["practice"]["answer"], "0.3")
        self.assertFalse(missing["answer"])
        self.assertIn("信息不足", missing["reason"])
        self.assertIs(server.independent_probability(pending), pending)
        for a in ("0", "0.1"):
            q = dict(original, prompt=original["prompt"].replace("0.5", a))
            result = server.independent_probability(q)
            self.assertEqual(result["status"], "insufficient")
            self.assertFalse(result["answer"])
            self.assertNotIn("practice", result)
