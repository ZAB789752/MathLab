"""Standard-library tests for the shipped course builder and offline artifact."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import build_lesson as builder

EXAMPLE = ROOT / "references" / "example-course.json"

class BuilderTests(unittest.TestCase):
    def raw(self):
        return json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def load(self, raw):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "course.json"
            path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            return builder.load_course(path)

    def test_example_generates_complete_offline_document(self):
        course = builder.load_course(EXAMPLE)
        html = builder.build_html(course)
        self.assertIn("connect-src 'none'", html)
        self.assertIn("form-action 'none'", html)
        self.assertNotRegex(html, r'<script\s+src=')
        self.assertNotRegex(html, r'<link\s+rel="stylesheet"\s+href=')
        style = re.search(r'<style>(.*?)</style>', html, re.DOTALL).group(1)
        self.assertEqual(len(re.findall(r'url\(data:font/woff2;base64,', style)), 20)
        self.assertNotRegex(style, r'url\((?!data:)')
        self.assertRegex(html, r'<script>/\* EXPORT_DATA \*/')
        self.assertIn('离线微课', html)
        self.assertIn('AI 生成课程与答案均待核对', html)
        self.assertNotIn('高中数学 · 互动示例卷', html)
        payload = re.search(r'const EXPORTED_PAPER=(.*?);\n/\* END_EXPORT_DATA \*/', html).group(1)
        self.assertEqual(json.loads(payload)['lesson'], course)
        self.assertEqual(course['status'], 'ai_unverified')
        self.assertEqual([x['id'] for x in course['steps']], ['1','2','3'])
        self.assertTrue(all(x['widget']['type'] == 'distribution_pdf' for x in course['steps']))

    def test_data_not_code(self):
        raw = self.raw()
        raw['title'] = '</script><img src=x onerror=alert(1)>\u2028\u2029end'
        raw['status'] = 'verified'
        raw['api_key'] = 'must-not-export-this'
        raw['steps'][0]['arbitrary_js'] = 'must-not-export-this-either'
        html = builder.build_html(self.load(raw))
        self.assertNotIn(raw['title'], html)
        self.assertNotIn('must-not-export-this', html)
        payload = re.search(r'const EXPORTED_PAPER=(.*?);\n/\* END_EXPORT_DATA \*/', html).group(1)
        self.assertNotIn('<', payload)
        self.assertIn(r'\u2028', payload)
        self.assertEqual(json.loads(payload)['lesson']['title'], raw['title'])
        self.assertEqual(json.loads(payload)['lesson']['status'], 'ai_unverified')
        reviewed = builder.build_html(self.load(raw), reviewed=True)
        self.assertIn('"status":"verified"', reviewed)

    def test_invalid_quizzes_and_widgets_rejected(self):
        for mutate in [
            lambda r: r['steps'][0]['quiz'].update(correct=True),
            lambda r: r['steps'][0]['quiz'].update(correct=20),
            lambda r: r['steps'][0]['quiz'].update(feedback=['x']),
            lambda r: r['steps'][0]['quiz'].update(options=['same', 'same']),
            lambda r: r['steps'][0]['retry'].update(answer=float('inf')),
            lambda r: r['steps'][0]['retry'].update(answer=10**1000),
            lambda r: r['steps'][0]['retry'].update(tolerance=-1),
            lambda r: r['steps'][0]['retry'].update(prompt=r['steps'][0]['quiz']['prompt']),
            lambda r: r['steps'][0].update(widget={'type':'script','params':{}}),
            lambda r: r['steps'][0]['widget']['params'].update(df1=0),
            lambda r: r['steps'][0].update(widget={'type':'ellipse','params':{'a':4,'b':5}}),
        ]:
            raw = self.raw(); mutate(raw)
            with self.subTest(raw=raw['steps'][0]['title'], mutate=mutate):
                with self.assertRaises((ValueError,TypeError,OverflowError)):
                    self.load(raw)

    def test_allowlist_and_math_bounds(self):
        examples = {
            'ellipse': {'a':5,'b':4}, 'quadratic': {'a':1,'b':-4,'c':3,'x':2},
            'circle_chord': {'r':5,'k':3}, 'parabola_tangent': {'p':2,'x':2},
            'binomial': {'n':5,'p':.5,'k':2}, 'log_symmetry': {'a':-2,'b':-.5,'x':1}
        }
        for kind,params in examples.items():
            raw = self.raw(); raw['steps'][0]['widget'] = {'type':kind,'params':params}
            self.assertEqual(self.load(raw)['steps'][0]['widget']['type'], kind)
        raw = self.raw(); raw['steps'][0]['widget'] = None
        self.assertIsNone(self.load(raw)['steps'][0]['widget'])

    def test_cli_writes_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'lesson.html'
            cmd = [sys.executable, str(SCRIPTS/'build_lesson.py'), str(EXAMPLE), str(p)]
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=d)
            self.assertEqual(result.returncode, 0, result.stderr)
            original = p.read_bytes()
            self.assertGreater(len(original), 700000)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True, cwd=d).returncode, 0)
            self.assertEqual(p.read_bytes(), original)
            duplicate = Path(d)/'dup.json'; duplicate.write_text('{"title":"one","title":"two","steps":[]}',encoding='utf-8')
            self.assertNotEqual(subprocess.run([sys.executable,str(SCRIPTS/'build_lesson.py'),str(duplicate),str(Path(d)/'new.html')],capture_output=True, cwd=d).returncode,0)
            self.assertFalse((Path(d)/'new.html').exists())

if __name__ == '__main__':
    unittest.main(verbosity=2)
