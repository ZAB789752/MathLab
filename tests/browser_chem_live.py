from pathlib import Path
import subprocess,sys,os,time,urllib.request,json,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
env={**os.environ,'PORT':'8767','MATH_API_BASE':'','MATH_API_KEY':'','MATH_MODEL':'','MATH_VISION':'0'}
api_calls=[]
class Mock(BaseHTTPRequestHandler):
 def do_POST(self):
  p=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  api_calls.append(p)
  if p['messages'][0]['content'].startswith('你是中国高中化学学习助教'):
   qs=json.loads(p['messages'][-1]['content'])['questions']
   out={'questions':[]}
   for q in qs:
    prompt=q['prompt']
    if '弱酸' in prompt:
     w=None; answer='等当点20 mL，缺少Ka无法确定pH。'
    else:
     w={'type':'titration','params':{'acid_ml':20,'acid_m':.1,'base_m':.2}}; answer='10 mL，pH=7。'
    out['questions'].append({'id':q['id'],'title':'新题解析','hint':'按物质的量守恒','steps':['按物质的量守恒计算。'],'answer':answer,'widget':w})
   result=json.dumps(out,ensure_ascii=False)
  else: result='已收到当前题号；强酸强碱理论等当点按物质的量守恒计算。'
  b=json.dumps({'choices':[{'message':{'content':result}}]},ensure_ascii=False).encode()
  self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
 def log_message(self,*a):pass
def start(env):
 server=subprocess.Popen([sys.executable,'server.py'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 for i in range(60):
  try:urllib.request.urlopen('http://127.0.0.1:'+env['PORT']+'/api/status',timeout=1).close();return server
  except Exception:time.sleep(.1)
 raise RuntimeError('server failed')
def slider(page,q,value,index=0):
 el=page.locator(f'#q-{q} input[type=range]').nth(index)
 el.evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input",{bubbles:true}))}',str(value))
def metrics(page,q):return page.locator(f'#q-{q} .readout').inner_text()
def checks(page):
 assert page.locator('.question').count()==7 and page.locator('.chem-widget svg').count()==7
 for v,ph in [(0,'1.00'),(10,'1.48'),(20,'7.00'),(25,'12.05')]:
  slider(page,1,v);assert ph in metrics(page,1),metrics(page,1)
 slider(page,2,1);assert metrics(page,2).count('0.50')==2
 slider(page,2,4);assert '0.20' in metrics(page,2) and '0.80' in metrics(page,2)
 page.locator('#q-3 select').select_option('0');assert '180°' in metrics(page,3)
 page.locator('#q-3 select').select_option('2');assert '109.5°' in metrics(page,3)
 svg=page.locator('#q-3 svg').inner_html();slider(page,3,100);assert page.locator('#q-3 svg').inner_html()!=svg
 for i,v in enumerate([4,3,2]):slider(page,4,v,i)
 assert '最简配平' in metrics(page,4)
 for i,v in enumerate([8,6,4]):slider(page,4,v,i)
 assert '可约分' in metrics(page,4)
 page.locator('#q-4 .widget-actions button').click();assert '未配平' in metrics(page,4)
 slider(page,5,2);assert '非挥发 Y' in metrics(page,5)
 slider(page,6,1);assert '羧基' in metrics(page,6)
 slider(page,7,2);assert '0.288' in metrics(page,7)
 page.locator('#q-1 .widget-actions button').click();assert '1.00' in metrics(page,1)
 page.locator('#nav button[data-q="1"]').click()
 page.locator('#q-1 details').last.locator('summary').click();assert 'pH=7' in page.locator('#q-1 .answer').inner_text()
 print('PASS: 7 chemistry widgets, controls, reset, hints, answer')
server=start(env)
mock=ThreadingHTTPServer(('127.0.0.1',0),Mock);threading.Thread(target=mock.serve_forever,daemon=True).start()
server2=start({**env,'PORT':'8768','MATH_API_BASE':f'http://127.0.0.1:{mock.server_port}/v1','MATH_MODEL':'TEST-MOCK-NOT-A-REAL-LLM'})
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--disable-gpu'])
  p=b.new_page(viewport={'width':1366,'height':900})
  errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
  p.goto('http://127.0.0.1:8767/')
  p.locator('#chemTab').click();checks(p)
  p.evaluate('window.scrollTo(0,0)');p.wait_for_timeout(600);p.screenshot(path='/tmp/mathlab-chem-desktop.png')
  for ext in ['pdf','docx','txt']:
   p.locator('#file').set_input_files(str(ROOT/'examples'/('化学示例试卷.'+ext)))
   p.wait_for_function("document.querySelector('#paperTitle').textContent==='化学示例试卷' && !document.querySelector('#uploadTop').disabled")
   assert p.locator('.question').count()==7 and p.locator('.question .badge.ok').count()==14
   p.locator('#demoSide').click()
  print('PASS: Chemistry 3 actual file uploads')
  text='1．25℃，20 mL 0.100 mol/L 的强一元酸与 0.200 mol/L 强一元碱进行理想中和。求等当点。\n2．25℃，20 mL 0.100 mol/L 的未知一元弱酸与 0.100 mol/L NaOH 进行理想中和。未给 Ka，求等当点体积和pH。'
  upload={'name':'new-test.txt','mimeType':'text/plain','buffer':text.encode()}
  p.locator('#file').set_input_files(upload)
  p.wait_for_function("document.querySelector('#paperTitle').textContent==='new-test' && !document.querySelector('#uploadTop').disabled")
  assert p.locator('.question').count()==2 and p.locator('.widget').count()==0
  assert '未配置 AI' in p.locator('#alert').inner_text()
  p.locator('#mathTab').click();assert p.locator('.question').count()==5
  p.locator('#chemTab').click();assert p.locator('.question').count()==2
  print('PASS: unseen offline import, no invented widgets and subject cache')
  p.goto('http://127.0.0.1:8768/')
  p.wait_for_function("document.querySelector('#mode').textContent.includes('AI 已配置')")
  p.locator('#chemTab').click();p.locator('#file').set_input_files(upload)
  p.wait_for_function("document.querySelector('#paperTitle').textContent==='new-test' && !document.querySelector('#uploadTop').disabled")
  assert p.locator('.question').count()==2 and p.locator('.widget').count()==1
  slider(p,1,10);assert '7.00' in metrics(p,1) and '10.00 mL' in metrics(p,1)
  assert p.locator('#q-2 .widget').count()==0
  p.locator('#q-2 details').last.locator('summary').click();assert '缺少Ka' in p.locator('#q-2 .answer').inner_text()
  p.locator('#q-1 .qfoot .paper-ask').click();p.locator('#chatInput').fill('为什么等当点是10mL？');p.locator('#send').click()
  p.wait_for_function("document.querySelector('#follow-1').textContent.includes('已收到当前题号')")
  assert '强一元酸' in api_calls[-1]['messages'][0]['content']
  assert 'TEST-MOCK' in api_calls[0]['model']
  print('PASS: HTTP mock model interface, new question params, missing information and follow-up')
  m=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
  m.on('pageerror',lambda e:errors.append(str(e)))
  m.goto('http://127.0.0.1:8767/')
  m.locator('#chemTab').click()
  assert m.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
  m.screenshot(path='/tmp/mathlab-chem-mobile.png')
  assert not errors,errors
  print('PASS: mobile layout, no JS errors')
  b.close()
finally:
 for s in (server,server2):
  s.terminate();s.wait(timeout=5)
 mock.shutdown()
