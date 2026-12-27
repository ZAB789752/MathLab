"""Optional E2E test. Install playwright and a Chromium browser before running."""
from pathlib import Path
import subprocess, sys, os, time, urllib.request, re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
env={**os.environ,"PORT":"8766","MATH_API_BASE":"","MATH_API_KEY":"","MATH_MODEL":"","MATH_VISION":"0"}
server=subprocess.Popen([sys.executable,"server.py"],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8766/api/status",timeout=1).close();break
        except Exception:time.sleep(.1)
    else: raise RuntimeError("server failed to start")
    with sync_playwright() as pw:
        launch={"headless":True,"args":["--no-sandbox"]}
        launch["executable_path"]=os.environ.get("CHROMIUM", "/usr/bin/chromium"); launch["args"] += ["--no-zygote", "--disable-dev-shm-usage", "--disable-gpu"]
        browser=pw.chromium.launch(**launch)
        page=browser.new_page(viewport={"width":1280,"height":900})
        errors=[];page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:8766/")
        page.wait_for_selector(".question")
        assert page.locator(".question").count()==5
        assert page.locator(".question .graph svg").count()==5
        def slider(q,v): page.locator(f"#q-{q} input[type=range]").evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))}",str(v))
        def metrics(q): return page.locator(f"#q-{q} .readout").inner_text()
        for angle in [0,45,90,160,270,360]:
            slider(1,angle); assert "10.00" in metrics(1),metrics(1)
        slider(2,2);assert "-1.00" in metrics(2)
        slider(3,-2);assert "-1.00" in metrics(3)
        slider(4,3);assert "8.00" in metrics(4)
        slider(4,5);assert "0.00" in metrics(4)
        page.locator("#q-4 .widget-actions button").click();assert "8.00" in metrics(4)
        slider(5,0.5);assert "31.25%" in metrics(5)
        page.locator("#nav button[data-q='3']").click();assert "第3题" in page.locator("#target").inner_text()
        page.locator("#q-3 details").last.locator("summary").click();assert "y=x−1" in page.locator("#q-3 .answer").inner_text()
        page.locator("#chatInput").fill("为什么");page.locator("#send").click();assert "离线演示" in page.locator("#follow-3").inner_text()
        for ext in ["pdf","docx","txt"]:
            page.locator("#file").set_input_files(str(ROOT/"examples"/("数学示例试卷."+ext)))
            page.wait_for_function("document.querySelector('#paperTitle').textContent==='数学示例试卷' && !document.querySelector('#uploadTop').disabled")
            assert page.locator(".question").count()==5
            assert page.locator(".question .badge.ok").count()==10
            page.locator("#demoSide").click()
        page.screenshot(path="/tmp/mathlab-desktop.png")
        mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
        mobile.on("pageerror",lambda e: errors.append(str(e)))
        mobile.goto("http://127.0.0.1:8766/")
        mobile.wait_for_selector(".mobile-nav")
        mobile.locator("#mobileNav button[data-q='1']").click()
        mobile.wait_for_timeout(600)
        assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        mobile.screenshot(path="/tmp/mathlab-mobile.png")
        assert not errors,errors
        browser.close()
        print("PASS: desktop/mobile UI, 5 dynamic components, navigation, hints, reset, offline chat, PDF/DOCX/TXT upload; no JS errors.")
finally:
    server.terminate();server.wait(timeout=5)
