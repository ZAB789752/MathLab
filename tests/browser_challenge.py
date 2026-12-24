"""Browser acceptance: challenge sliders, proof, standalone export, no network/secret."""
import os,sys,time,threading,urllib.request,tempfile
from pathlib import Path
import uvicorn
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));import server
srv=uvicorn.Server(uvicorn.Config(server.app,host="127.0.0.1",port=8773,log_level="error"))
t=threading.Thread(target=srv.run,daemon=True);t.start()
try:
 for _ in range(60):
  try:urllib.request.urlopen("http://127.0.0.1:8773/api/status",timeout=1).close();break
  except Exception:time.sleep(.1)
 else:raise RuntimeError("server failed")
 with sync_playwright() as pw:
  opts={"headless":True,"args":["--no-sandbox","--no-zygote","--disable-dev-shm-usage","--disable-gpu"]}
  if os.getenv("CHROMIUM"):opts["executable_path"]=os.getenv("CHROMIUM")
  b=pw.chromium.launch(**opts);p=b.new_page(viewport={"width":1440,"height":960},accept_downloads=True);errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
  p.goto("http://127.0.0.1:8773/");p.locator("#challengeHero").click();assert p.locator("#q-18").count()==1
  assert p.locator("#q-18 .katex").count()>=10
  p.get_by_text("第一问：b = 0",exact=True).click();assert "0.00" in p.locator("#q-18 .readout").inner_text()
  p.get_by_text("反例 b = −1",exact=True).click();assert "不满足条件" in p.locator("#q-18 .readout").inner_text()
  p.get_by_text("临界 b = −2/3",exact=True).click();assert p.locator("#q-18 .metric").last.locator("strong").inner_text()=="满足条件"
  p.locator("#q-18 .widget").scroll_into_view_if_needed();p.screenshot(path="/tmp/mathlab-v043-challenge.png")
  p.get_by_text("查看分步解析与答案",exact=True).click();assert p.locator(".answer .katex").count()>=3
  p.locator("#modelPanel summary").click();p.locator("#providerSelect").select_option("deepseek");p.locator("#providerKey").fill("NOT_A_REAL_SECRET_DO_NOT_EXPORT");p.locator("#applyProvider").click()
  with p.expect_download(timeout=60000) as dl:p.locator("#exportTop").click()
  out=Path("/tmp/MathLab-Export-Challenge.html");dl.value.save_as(out);html=out.read_text()
  assert "NOT_A_REAL_SECRET_DO_NOT_EXPORT" not in html and "const EXPORTED_PAPER=" in html and ("data:font/" in html or "data:application/" in html)
  offline=b.new_context(offline=True);op=offline.new_page();op.on("pageerror",lambda e:errors.append(str(e)));op.goto(out.as_uri());assert op.locator("#q-18").count()==1
  assert op.locator("#q-18 .katex").count()>=10
  op.get_by_text("反例 b = −1",exact=True).click();assert "不满足条件" in op.locator(".readout").inner_text()
  assert not op.locator("#uploadTop").is_visible()
  mobile=b.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True);mobile.on("pageerror",lambda e:errors.append(str(e)));mobile.goto("http://127.0.0.1:8773/");mobile.locator("#challengeHero").click();assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth");mobile.screenshot(path="/tmp/mathlab-v043-mobile.png");assert not errors,errors
  print("PASS: real browser challenge, derivative/threshold presets, formula, offline HTML export with embedded fonts and no test secret, offline interaction, mobile.");b.close()
finally:srv.should_exit=True;t.join(timeout=5)
