"""Opt-in regression against externally sourced exam PDFs (not distributed here).
Usage: python tests/real_papers.py PATH_TO_PDFS [--browser]
See docs/REAL_PAPER_TESTS.md for sources and expected coverage.
"""
from pathlib import Path
import sys, json, os, subprocess, time, urllib.request
from unittest.mock import patch
from fastapi.testclient import TestClient
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); import server
CASES={
 'math-2023-I-archive.pdf':22, 'math-2024-I.pdf':19, 'math-2024-II.pdf':19,
 'math-2025-I-archive.pdf':19,'math-2026-I-archive.pdf':19,
 'chem-2024-JS.pdf':17,'chem-2025-GD.pdf':20,
 'math-2023-I.pdf':0,'math-2025-I.pdf':0,'chem-2023-JS.pdf':0,
 'chem-2024-GD.pdf':0,'chem-2024-ZJ.pdf':0,'chem-2025-HB.pdf':0,
}
def main(folder):
 c=TestClient(server.app); runs=[]
 with patch.object(server,'configured',return_value=False):
  for name,n in CASES.items():
   p=folder/name; subject='chemistry' if name.startswith('chem') else 'math'
   r=c.post('/api/import',files={'file':(name,p.read_bytes(),'application/pdf')},data={'subject':subject})
   j=r.json(); ids=[q['number'] for q in j.get('questions',[])]
   if n:
    assert r.status_code==200 and ids==[str(i) for i in range(1,n+1)],(name,r.status_code,ids)
    assert all(q['status']=='pending' and not q['widget'] for q in j['questions']),name
    assert all('【答案】' not in q['prompt'] for q in j['questions']),name
   else: assert r.status_code==400 and ('视觉识别' in j['detail']), (name,j)
   runs.append({'file':name,'expected':n,'recognized':len(ids),'status':r.status_code,'warnings':j.get('warnings',[j.get('detail')])})
 print(json.dumps(runs,ensure_ascii=False,indent=2));print(f'PASS: {len(runs)} PDFs: {sum(cases>0 for cases in CASES.values())} numbered papers ({sum(CASES.values())} questions); {sum(cases==0 for cases in CASES.values())} scan-safe refusals.')
def browser(folder):
 from playwright.sync_api import sync_playwright
 env={**os.environ,'PORT':'8769','MATH_API_BASE':'','MATH_API_KEY':'','MATH_MODEL':'','MATH_VISION':'0'}
 proc=subprocess.Popen([sys.executable,'server.py'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  for _ in range(60):
   try: urllib.request.urlopen('http://127.0.0.1:8769/api/status',timeout=1).close();break
   except Exception:time.sleep(.1)
  else:raise RuntimeError('server failed')
  with sync_playwright() as pw:
   opts={'headless':True,'args':['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--disable-gpu']}
   if os.getenv('CHROMIUM'):opts['executable_path']=os.environ['CHROMIUM']
   b=pw.chromium.launch(**opts);p=b.new_page(viewport={'width':1366,'height':900});errors=[]
   p.on('pageerror',lambda e: errors.append(str(e)));p.goto('http://127.0.0.1:8769/')
   for name,n in CASES.items():
    p.locator('#chemTab' if name.startswith('chem') else '#mathTab').click()
    p.locator('#file').set_input_files(str(folder/name));p.wait_for_function("!document.querySelector('#uploadTop').disabled")
    if n:
     p.wait_for_function('(name)=>document.querySelector("#paperTitle").textContent===name',arg=Path(name).stem)
     assert p.locator('.question').count()==n,(name,p.locator('.question').count())
     assert p.locator('.question .widget').count()==0
     p.locator(f'#nav button[data-q="{n}"]').click()
     assert f'第{n}题' in p.locator('#target').inner_text()
    else: assert '视觉识别' in p.locator('#alert').inner_text(),name
   assert not errors,errors
   b.close();print('PASS: all 13 files uploaded via real browser, numbered navigation and scan error shown correctly; no JS exceptions.')
 finally:proc.terminate();proc.wait(timeout=5)
if __name__=='__main__':
 folder=Path(sys.argv[1]).resolve(); main(folder)
 if '--browser' in sys.argv:browser(folder)
