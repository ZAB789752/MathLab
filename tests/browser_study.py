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
        if Path("/usr/lib/chromium/chromium").exists(): launch["executable_path"]="/usr/bin/chromium"
        browser=pw.chromium.launch(**launch)
        page=browser.new_page(viewport={"width":1280,"height":900})
        errors=[];page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:8766/")
        page.wait_for_selector(".question")
        page.set_default_timeout(4000)
        page.locator("#file").set_input_files(str(ROOT/"examples/study.txt"))
        def click(label):
            page.locator("#study").get_by_role("button", name=label, exact=True).click()
        def answer(value):
            page.locator("#study textarea").fill(value)
            click("提交答案")
            return page.locator("#study").inner_text()
        def start():
            page.locator("#q-2").get_by_text("从这题开始").click()
            assert "P(A)=0.5" in page.locator("#study").inner_text()
        page.locator("#q-3").get_by_text("请核对条件",exact=True).wait_for()
        start()
        click("直接看解析")
        assert "0.4" in page.locator("#study").inner_text()
        click("改编补练")
        assert "非原题" in page.locator("#study").inner_text()
        click("先做")
        assert "首次作答正确" in answer("0.3")
        click("回到原题")
        click("先做")
        assert "非首次" in answer("0.4")
        click("下一题")
        assert "信息不足" in page.locator("#study").inner_text()
        click("返回试卷")
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            with page.expect_download() as download:
                page.click("#exportTop")
            path=Path(folder)/"study.html"
            download.value.save_as(path)
            page.context.set_offline(True)
            page.goto("about:blank")
            page.set_content(path.read_text(encoding="utf-8"))
            start()
            click("先做")
            assert "首次作答正确" in answer("0.4")
        assert not errors,errors
        print("PASS upload, study, practice, missing condition, offline export")
finally:
    server.terminate()
    server.wait()
