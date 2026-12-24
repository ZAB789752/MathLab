import sys, unittest, json, os, concurrent.futures
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from io import BytesIO
from PIL import Image,ImageDraw
import fitz
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import server, providers, visual_paper

def paper(pages=1):
    pdf=fitz.open()
    for i in range(pages):
        pg=pdf.new_page();pg.insert_text((60,60),f'Question {i+1}: ellipse x^2/25+y^2/9=1.')
    data=pdf.tobytes();pdf.close();return data

def response(i=1,start=1,b=3,needs=False):
    return {'id':str(i),'prompt':'椭圆 x²/25 + y²/9 = 1，求焦距。','start_view':start,'source_views':[start],'needs_review':needs,'title':'椭圆焦点','steps':['c²=a²−b²。','c=4。'],'answer':'8','hint':'使用焦距定义','widget':{'type':'ellipse','params':{'a':5,'b':b}}}

class Multi(unittest.TestCase):
    def setUp(self):self.c=TestClient(server.app)
    def run_import(self,provider='deepseek',base='',data=None):
        return self.c.post('/api/import',files={'file':('paper.pdf',data or paper(),'application/pdf')},data={'provider':provider,'api_key':'test-key-only','api_base':base,'subject':'math'})
    def test_deepseek_one_call_direct(self):
        with patch.object(server,'call_model',return_value=json.dumps({'expected_count':1,'questions':[response()]})) as m:
            r=self.run_import();self.assertEqual(r.status_code,200,r.text);j=r.json();self.assertEqual(j['analysis_mode'],'multimodal_direct');self.assertEqual(j['batch_count'],1)
            self.assertEqual(len(j['questions']),1);self.assertEqual(j['questions'][0]['widget']['params']['b'],3);self.assertEqual(m.call_count,1)
            content=m.call_args.args[0][-1]['content'];self.assertTrue(any(x.get('type')=='image_url' for x in content));self.assertIn('一次返回',m.call_args.args[0][0]['content']);self.assertTrue(m.call_args.kwargs['json_mode']);self.assertIn('data:image/jpeg;base64,',j['source_pages']['1']['url'])
        self.assertNotEqual(providers.config()['key'],'test-key-only')
    def test_qwen_endpoint_and_config_isolation(self):
        def mock(*a,**kw):
            c=providers.config();self.assertEqual(c['model'],'qwen3-vl-plus');self.assertEqual(c['base'],'https://abc.cn-beijing.maas.aliyuncs.com/compatible-mode/v1');return json.dumps({'questions':[response()]})
        with patch.object(server,'call_model',side_effect=mock):
            self.assertEqual(self.run_import('qwen','https://abc.cn-beijing.maas.aliyuncs.com/compatible-mode/v1').status_code,200)
        self.assertNotEqual(providers.config()['provider'],'qwen')
    def test_bailian_deepseek_actual_official_provider(self):
        def mock(*a,**kw):
            c=providers.config();self.assertEqual(c['model'],'deepseek-v4.1-flash');self.assertEqual(c['base'],'https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1');return json.dumps({'questions':[response()]})
        with patch.object(server,'call_model',side_effect=mock):
            r=self.run_import('bailian_deepseek');self.assertEqual(r.status_code,200,r.text)
        for host in ['https://cn-beijing.maas.qianwenaiapi.com.evil.example/compatible-mode/v1','https://evil.example/compatible-mode/v1']:
            with self.assertRaises(ValueError):providers.selected('bailian_deepseek','test-key',host)
    def test_official_hosts_only(self):
        for host in ['https://evil.example/compatible-mode/v1','https://dashscope.aliyuncs.com.evil.example/compatible-mode/v1','https://dashscope.aliyuncs.com@evil.example/compatible-mode/v1','http://dashscope.aliyuncs.com/compatible-mode/v1','https://dashscope.aliyuncs.com:444/compatible-mode/v1','https://dashscope.aliyuncs.com/compatible-mode/v1?x=y']:
            with self.subTest(host=host):
                with patch.object(server,'call_model') as m:
                    self.assertEqual(self.run_import('qwen',host).status_code,400);m.assert_not_called()
    def test_invalid_key_offline(self):
        r=self.c.post('/api/import',files={'file':('paper.pdf',paper(),'application/pdf')},data={'provider':'deepseek','api_key':''});self.assertEqual(r.status_code,400)
    def test_uncertain_suppresses_widget_and_answer(self):
        with patch.object(server,'call_model',return_value=json.dumps({'questions':[response(needs=True)]})):
            j=self.run_import().json();q=j['questions'][0];self.assertEqual(q['status'],'pending');self.assertIsNone(q['widget']);self.assertFalse(q['answer'])
    def test_long_pdf_batches_and_duplicate_guard(self):
        outputs=[{'expected_count':8,'questions':[response(i,i) for i in range(1,5)]},{'questions':[response(i,i) for i in range(5,9)]+[response(4,4)]}]
        with patch.object(server,'call_model',side_effect=[json.dumps(x) for x in outputs]) as m:
            j=self.run_import(data=paper(8)).json();self.assertEqual(j['batch_count'],2);self.assertEqual([q['id'] for q in j['questions']],list('12345678'));self.assertEqual(m.call_count,2);self.assertTrue(any('拒绝该条' in x for x in j['warnings']))
    def test_partial_failure(self):
        with patch.object(server,'call_model',side_effect=[json.dumps({'expected_count':8,'questions':[response()]}),ValueError('测试失败')]):
            r=self.run_import(data=paper(8));self.assertEqual(r.status_code,200,r.text);self.assertTrue(any('解析失败' in x for x in r.json()['warnings']))
    def test_long_image_split(self):
        b=BytesIO();Image.new('RGB',(800,4800),'white').save(b,'PNG');v=visual_paper.image_views('long.png',b.getvalue());self.assertGreater(len(v),2);self.assertTrue(all(x['url'].startswith('data:image/jpeg;base64,') for x in v))
    def test_corrected_prompt_updates_answer_widget(self):
        row=response(b=4);row['answer']='6';row['steps']=['c²=25−16=9','焦距=6。']
        with patch.object(server,'call_model',return_value=json.dumps({'questions':[row]})):
            j=self.c.post('/api/revise',json={'provider':'deepseek','api_key':'fake','subject':'math','question':{'id':'1','source_views':[1]},'corrected_prompt':'椭圆 x²/25+y²/16=1，求焦距。'}).json()
            self.assertIn('16',j['question']['prompt']);self.assertEqual(j['question']['widget']['params']['b'],4);self.assertEqual(j['question']['answer'],'6')
    def test_chat_attaches_sources(self):
        img=visual_paper.image_views('x.pdf',paper())[0]['url']
        with patch.object(server,'call_model',return_value='收到原卷。') as m:
            r=self.c.post('/api/chat',json={'provider':'deepseek','api_key':'fake','question':{'id':'1','prompt':'椭圆'},'message':'为什么','source_images':[img]});self.assertEqual(r.status_code,200);self.assertEqual(m.call_args.args[0][-1]['content'][1]['type'],'image_url')
    def test_cross_origin_rejected(self):
        r=self.c.post('/api/chat',headers={'Origin':'https://elsewhere.example'},json={'question':{'id':'1'},'message':'test'})
        self.assertEqual(r.status_code,403)
    def test_real_transport_payload_and_secret_boundary(self):
        from io import BytesIO
        class Fake:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,*args):return json.dumps({'choices':[{'message':{'content':'{}'},'finish_reason':'stop'}]}).encode()
        class Open:
            def open(self,req,timeout):
                self.req=req;return Fake()
        for p,url,model in [('deepseek','https://api.deepseek.com','deepseek-flash'),('qwen','https://x.cn-beijing.maas.aliyuncs.com/compatible-mode/v1','qwen3-vl-plus')]:
            o=Open()
            with providers.use(p,'only-test-secret',url),patch.object(server.urllib.request,'build_opener',return_value=o):
                server.call_model([{'role':'user','content':[{'type':'text','text':'JSON'},{'type':'image_url','image_url':{'url':'data:image/jpeg;base64,abc'}}]}],json_mode=True)
                data=json.loads(o.req.data);self.assertEqual(o.req.full_url,url+'/chat/completions');self.assertEqual(o.req.headers['Authorization'],'Bearer only-test-secret');self.assertEqual(data['model'],model);self.assertEqual(data['response_format'],{'type':'json_object'});self.assertNotIn('only-test-secret',o.req.data.decode())
                if p=='qwen':self.assertFalse(data['enable_thinking'])
    def test_page_range_preserves_actual_page_numbers(self):
        data=paper(22)
        with self.assertRaises(ValueError):visual_paper.image_views('x.pdf',data)
        v=visual_paper.image_views('x.pdf',data,'3-5');self.assertEqual([x['label'] for x in v],['第 3 页','第 4 页','第 5 页'])
        with self.assertRaises(ValueError):visual_paper.image_views('x.pdf',data,'21-23')
    def test_usage_when_provider_returns_tokens(self):
        with providers.use('deepseek','synthetic-key'):
            providers.mark_attempt();providers.record_usage({'prompt_tokens':125,'completion_tokens':20});providers.mark_attempt()
            self.assertEqual(providers.usage_summary(),{'requests':2,'reported_requests':1,'input_tokens':125,'output_tokens':20})
        self.assertIsNone(providers.usage_summary())
    def test_scan_is_actual_image_request_without_text(self):
        data=BytesIO();Image.new('RGB',(400,700),'white').save(data,format='PDF')
        with patch.object(server,'call_model',return_value=json.dumps({'questions':[response()]})) as m:
            r=self.run_import(data=data.getvalue());self.assertEqual(r.status_code,200,r.text);self.assertEqual(m.call_count,1)
if __name__=='__main__':unittest.main()
