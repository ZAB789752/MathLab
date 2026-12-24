"""Real browser + local API, with an explicit synthetic response (no paid model calls)."""
import os,sys,json,time,threading,urllib.request
from pathlib import Path
from io import BytesIO
from unittest.mock import patch
from PIL import Image,ImageDraw
import uvicorn
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import server,providers
calls=[]
def mock(messages, max_tokens=6500,json_mode=False):
 c=providers.config();content=messages[-1]['content']; calls.append((c['provider'],c['model'],content,json_mode))
 text=' '.join(x['text'] for x in content if x.get('type')=='text') if isinstance(content,list) else content
 if '修正' in text or 'y²/16' in text:
  q={'id':'1','title':'椭圆（修正后）','steps':['c²=25−16=9','焦距=6。'],'answer':'6','hint':'c=3','widget':{'type':'ellipse','params':{'a':5,'b':4}}}
 else:
  q={'id':'1','title':'椭圆焦点','prompt':'椭圆 x²/25+y²/9=1，求焦距。','start_view':1,'source_views':[1],'needs_review':False,'steps':['c²=25−9=16','焦距=8。'],'answer':'8','hint':'c=4','widget':{'type':'ellipse','params':{'a':5,'b':3}}}
 return json.dumps({'expected_count':1,'questions':[q]},ensure_ascii=False) if json_mode else '已结合原卷回答。'
with patch.object(server,'call_model',side_effect=mock):
 srv=uvicorn.Server(uvicorn.Config(server.app,host='127.0.0.1',port=8770,log_level='error'));t=threading.Thread(target=srv.run,daemon=True);t.start()
 try:
  for _ in range(60):
   try:urllib.request.urlopen('http://127.0.0.1:8770/api/status',timeout=1).close();break
   except Exception:time.sleep(.1)
  else:raise RuntimeError('server failed')
  scan=Image.new('RGB',(800,1100),'white');ImageDraw.Draw(scan).text((40,60),'1. Ellipse x^2/25+y^2/9=1, foci?',fill='black');buf=BytesIO();scan.save(buf,'PDF');file={'name':'mock-scanned-paper.pdf','mimeType':'application/pdf','buffer':buf.getvalue()}
  with sync_playwright() as pw:
   opts={'headless':True,'args':['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--disable-gpu']}
   if os.getenv('CHROMIUM'):opts['executable_path']=os.environ['CHROMIUM']
   b=pw.chromium.launch(**opts);p=b.new_page(viewport={'width':1366,'height':900});errors=[];p.on('pageerror',lambda e: errors.append(str(e)));p.goto('http://127.0.0.1:8770/')
   p.locator('#modelPanel summary').click();p.locator('#providerSelect').select_option('deepseek');p.locator('#providerKey').fill('synthetic-key');p.locator('#applyProvider').click();assert 'DeepSeek Flash' in p.locator('#modelSummary').inner_text();assert p.locator('#providerKey').input_value()==''
   p.locator('#file').set_input_files(file);p.wait_for_function("document.querySelector('#paperTitle').textContent==='mock-scanned-paper' && !document.querySelector('#uploadTop').disabled")
   assert p.locator('.question').count()==1 and p.locator('.widget').count()==1;assert len(calls)==1 and calls[0][0]=='deepseek' and calls[0][1]=='deepseek-flash';assert any(x['type']=='image_url' for x in calls[0][2]);assert p.locator('.source-page').count()==1
   p.get_by_text('查看原卷图像 · 核对识别',exact=True).click();assert p.locator('.source-page').is_visible();p.wait_for_function("document.querySelector('.source-page').naturalWidth>0")
   p.get_by_text('识别有误？修正题干',exact=True).click();p.get_by_label('修正题干').fill('椭圆 x²/25+y²/16=1，求焦距。');p.get_by_text('按修正内容重新解析（调用模型）',exact=True).click();p.wait_for_function("document.querySelector('#q-1 .prompt').textContent.includes('16') && document.querySelector('#q-1 .answer').textContent==='6'")
   p.locator('#q-1 input[type=range]').evaluate("el=>{el.value=0;el.dispatchEvent(new Event('input',{bubbles:true}))}")
   assert all(v in p.locator('#q-1 .readout').inner_text() for v in ['10.00','8.00','2.00']),p.locator('#q-1 .readout').inner_text()
   assert len(calls)==2
   p.locator('#chatInput').fill('解释条件');p.locator('#send').click();p.wait_for_function("document.querySelector('#follow-1').textContent.includes('已结合原卷回答')");assert any(x['type']=='image_url' for x in calls[-1][2]);assert len(calls)==3
   p.locator('#providerSelect').select_option('qwen');p.locator('#providerKey').fill('qwen-test-key');p.locator('#providerBase').fill('https://test.cn-beijing.maas.aliyuncs.com/compatible-mode/v1');p.locator('#applyProvider').click();assert 'Qwen3-VL-Plus' in p.locator('#modelSummary').inner_text();p.locator('#file').set_input_files(file);p.wait_for_function("!document.querySelector('#uploadTop').disabled && document.querySelector('#q-1 .prompt').textContent.includes('/9')")
   assert len(calls)==4 and calls[-1][0]=='qwen' and calls[-1][1]=='qwen3-vl-plus'
   assert p.evaluate('localStorage.length')==0
   p.locator('#providerSelect').select_option('offline');p.locator('#applyProvider').click();assert '离线' in p.locator('#modelSummary').inner_text();assert len(calls)==4
   mobile=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);mobile.on('pageerror',lambda e:errors.append(str(e)));mobile.goto('http://127.0.0.1:8770/');mobile.locator('#modelPanel summary').click();mobile.locator('#providerSelect').select_option('qwen');assert mobile.locator('#providerBase').is_visible();assert mobile.evaluate('document.documentElement.scrollWidth <= window.innerWidth');assert not errors,errors
   b.close();print('PASS: real browser provider switch, direct scan image, one call, source preview, corrected answer/widget, visual follow-up, no persistent key, mobile layout.')
 finally:srv.should_exit=True;t.join(timeout=5)
