"""Synthetic, redistribution-safe regressions from issues found on real papers."""
import sys,unittest,json
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

class PaperRegression(unittest.TestCase):
    def test_instructions_nested_and_appendix(self):
        text='''注意事项：
1. 请填写个人信息。
2. 请在答题卡上答题。
一、选择题：本题共2小题。
1. 原题甲。
A. 第一选项
2. 原题乙。
二、解答题：本题共1小题。
3. 原题丙。
1) 子问甲
2) 子问乙
一、选择题：附答案
1. 答案 A
2. 答案 B
'''
        qs=server.split_questions(text)
        self.assertEqual([q['number'] for q in qs],['1','2','3'])
        self.assertIn('2) 子问乙',qs[-1]['prompt'])
        self.assertNotIn('非选择题',qs[1]['prompt'])
        self.assertNotIn('附答案',qs[-1]['prompt'])
        self.assertNotIn('个人信息',qs[0]['prompt'])
    def test_inline_key_and_blank_number(self):
        qs=server.split_questions('一、单选题\n1．第一题\n【答案】A\n【解析】不应保留\n2．\n第二题\n【答案】B')
        self.assertEqual([q['number'] for q in qs],['1','2'])
        self.assertEqual(qs[0]['prompt'],'第一题')
        self.assertEqual(qs[1]['prompt'],'第二题')
    def test_decimal_and_gap(self):
        qs=server.split_questions('一、选择题\n1. 第一题\n4. 误识别的数据行\n2. 第二题\n3. 第三题')
        self.assertEqual([q['number'] for q in qs],['1','2','3'])
        self.assertIn('4. 误识别',qs[0]['prompt'])
    def test_radical_headings(self):
        qs=server.split_questions('⼀、单选题\n1. 第一题\n⼆、多选题\n2. 第二题\n三、填空题\n3. 第三题')
        self.assertEqual([q['number'] for q in qs],['1','2','3'])
    def test_weak_titration_rejected(self):
        w={'type':'titration','params':{'acid_ml':20,'acid_m':.1,'base_m':.1}}
        self.assertIsNone(server.question_widget('用 NaOH 滴定醋酸，求pH。',w,'chemistry'))
        self.assertIsNone(server.question_widget('某未知溶液的 pH。',w,'chemistry'))
        self.assertEqual(server.question_widget('用 NaOH 滴定盐酸。',w,'chemistry')['type'],'titration')
    def test_damage_blocks_model(self):
        client=TestClient(server.app)
        with patch.object(server,'configured',return_value=True),patch.object(server,'extract_document',return_value=('1. 公式损坏', ['PDF 文字层含无法可靠还原的公式字符；请使用视觉识别核对，暂不自动解题。'])),patch.object(server,'call_model') as mock:
            r=client.post('/api/import',files={'file':('a.pdf',b'pdf','application/pdf')})
            self.assertEqual(r.status_code,200);self.assertEqual(r.json()['questions'][0]['status'],'pending');mock.assert_not_called()
    def test_missing_numbers_warn(self):
        client=TestClient(server.app)
        with patch.object(server,'configured',return_value=False):
            r=client.post('/api/import',files={'file':('a.txt','本试卷共 3 小题\n一、选择题\n1. 甲\n3. 丙'.encode(),'text/plain')})
            self.assertEqual(r.status_code,200);self.assertTrue(any('不连续' in x for x in r.json()['warnings']))

if __name__=='__main__':unittest.main()
