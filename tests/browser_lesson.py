"""Chromium acceptance: offline micro-course, feedback, retry, skip, export, mock AI, mobile."""
import os,sys,time,threading,urllib.request,tempfile,json
from pathlib import Path
import uvicorn
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));import server
srv=uvicorn.Server(uvicorn.Config(server.app,host='127.0.0.1',port=8774,log_level='error'))
t=threading.Thread(target=srv.run,daemon=True);t.start()
try:
 for _ in range(60):
  try:urllib.request.urlopen('http://127.0.0.1:8774/api/status',timeout=1).close();break
  except Exception:time.sleep(.1)
 else:raise RuntimeError('server failed')
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']);p=b.new_page(viewport={'width':1400,'height':950},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  p.goto('http://127.0.0.1:8774/');assert p.locator('#thread article').count()==5
  p.locator('#lessonModeBtn').click();p.locator('#lessonDemo').click();assert p.locator('.lesson-step').count()==1;assert not p.locator('.lesson-pass').count();assert p.locator('.lesson-option input').count()==4
  p.locator('.lesson-density input').fill('12');assert '12' in p.locator('.lesson-density .readout').inner_text();p.screenshot(path='/tmp/mathlab-v050-lesson.png',full_page=True)
  s=p.locator('#lesson-step-1');s.locator('.lesson-option input').nth(0).check();s.get_by_text('提交答案',exact=True).click();assert s.get_by_text('✗ 这次不对').is_visible();assert p.locator('.lesson-step').count()==1
  s.get_by_text('补练一道同类题',exact=True).click();q=s.locator('.lesson-quiz').last;q.locator('.lesson-number').fill('7');q.get_by_text('提交答案',exact=True).click();assert q.get_by_text('✓ 回答正确').is_visible();assert '答对 1' in p.locator('#lessonProgressText').inner_text();q.get_by_text('继续学习 →',exact=True).click();assert p.locator('.lesson-step').count()==2
  s=p.locator('#lesson-step-2');s.get_by_text('暂时跳过',exact=True).click();s.get_by_text('继续学习 →',exact=True).click();assert '已完成 2/5 · 答对 1' in p.locator('#lessonProgressText').inner_text()
  s=p.locator('#lesson-step-3');s.locator('.lesson-option input').nth(0).check();s.get_by_text('提交答案',exact=True).click();s.get_by_text('继续学习 →',exact=True).click()
  s=p.locator('#lesson-step-4');s.locator('.lesson-number').fill('abc');assert s.get_by_text('提交答案',exact=True).is_disabled();s.locator('.lesson-number').fill('18');s.get_by_text('提交答案',exact=True).click();s.get_by_text('继续学习 →',exact=True).click()
  s=p.locator('#lesson-step-5');s.locator('.lesson-option input').nth(2).check();s.get_by_text('提交答案',exact=True).click();s.get_by_text('查看学习报告',exact=True).click();assert '仍需复习' in p.locator('.lesson-summary').inner_text();assert '已完成 5/5 · 答对 4 · 首次答对 3' in p.locator('#lessonProgressText').inner_text()
  p.locator('#paperModeBtn').click();assert p.locator('#thread article').count()==5 and p.locator('#thread').is_visible();p.locator('#lessonModeBtn').click();assert p.locator('.lesson-summary').is_visible()
  p.locator('#modelPanel summary').click();p.locator('#providerSelect').select_option('deepseek');p.locator('#providerKey').fill('TEST_ONLY_SECRET');p.locator('#applyProvider').click()
  with p.expect_download(timeout=60000) as dl:p.locator('#exportTop').click()
  out=Path('/tmp/mathlab-micro-course.html');dl.value.save_as(out);text=out.read_text();assert 'TEST_ONLY_SECRET' not in text and 'const EXPORTED_PAPER={"lesson":' in text
  offline=b.new_context(offline=True);op=offline.new_page();op.on('pageerror',lambda e:errors.append(str(e)));op.goto(out.as_uri());assert op.locator('.lesson-step').count()==1 and op.locator('.lesson-step .katex').count()>0;assert not op.locator('#lessonGenerate').is_visible();op.locator('.lesson-option input').nth(1).check();op.get_by_text('提交答案',exact=True).click();assert op.get_by_text('✓ 回答正确').is_visible()
  # User-generated plan pathway with deterministic intercepted model response (no paid API call).
  course=p.evaluate('structuredClone(DISTRIBUTION_COURSE)');course['title']='模拟 AI 微课';course['status']='ai_unverified';p.route('**/api/lesson',lambda route:route.fulfill(json={'course':course,'usage':{'requests':1,'reported_requests':1,'input_tokens':100,'output_tokens':200}}));p.locator('#lessonTopic').fill('模拟主题');p.locator('#lessonGenerate').click();p.get_by_text('模拟 AI 微课',exact=True).last.wait_for();assert p.locator('.lesson-step').count()==1;assert '待核对' in p.locator('.lesson-plan').inner_text();assert 'Token' in p.locator('#lessonStatus').inner_text()
  phone=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);phone.on('pageerror',lambda e:errors.append(str(e)));phone.goto('http://127.0.0.1:8774/');phone.locator('#lessonModeBtn').click();phone.locator('#lessonDemo').click();assert phone.evaluate('document.documentElement.scrollWidth <= window.innerWidth');phone.screenshot(path='/tmp/mathlab-v050-mobile.png',full_page=True);assert not errors,errors
  print('PASS: offline 5-step course, choice/numeric, wrong feedback, retry, skip, real progress, mode preservation, offline HTML export, mocked model plan, mobile.');b.close()
finally:srv.should_exit=True;t.join(timeout=5)
