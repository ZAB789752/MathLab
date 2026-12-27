"""Exercise the public UI with synthetic data and a local mock only."""
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
from unittest.mock import patch

from playwright.sync_api import sync_playwright
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server

url = "http://127.0.0.1:8779/"
srv = uvicorn.Server(uvicorn.Config(server.app, host="127.0.0.1", port=8779, log_level="error"))
thread = threading.Thread(target=srv.run, daemon=True)
with patch.dict(os.environ, {"MATH_MODEL": "", "MATH_API_BASE": "", "MATH_API_KEY": ""}), \
     patch.object(server, "call_model", side_effect=[ValueError("mock"), "示例回答", "补充说明"]) as mock, \
     sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    thread.start()
    try:
        for _ in range(80):
            if srv.started:
                break
            time.sleep(.05)
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox", "--disable-gpu"])
        p = browser.new_page(accept_downloads=True)
        p.set_default_timeout(5000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(url)
        box = p.locator("#review")

        def click(label):
            box.get_by_role("button", name=label, exact=True).click()

        def answer(value):
            box.get_by_label("本题答案").fill(value)
            click("提交答案")

        p.locator("#reviewBtn").click()
        click("开始训练")
        box.get_by_placeholder("哪里没懂？输入追问…").fill("为什么")
        click("发送追问")
        assert "自由追问需" in box.inner_text() and not mock.called
        box.locator("input[type=range]").fill("0")
        assert "= 0.00" in box.locator("output").inner_text()
        answer("1/0")
        assert "分母不能为零" in box.inner_text()
        answer("12345678")
        assert "需补练" in box.inner_text()
        click("再练一道")
        answer("0")
        click("继续学习")
        answer("2 / 8")
        assert "答对 2" in box.inner_text()
        p.reload()
        p.locator("#reviewBtn").click()
        assert "答对 2" in box.inner_text()
        click("继续学习")
        answer("50%")
        click("继续学习")
        click("跳过")
        assert "答对 3" in box.inner_text()
        p.locator("#modelPanel summary").click()
        p.locator("#providerSelect").select_option("deepseek")
        p.locator("#providerKey").fill("synthetic-only-review")
        p.locator("#applyProvider").click()
        ask = box.get_by_placeholder("哪里没懂？输入追问…")
        ask.fill("SYNTHETIC-QUESTION")
        click("发送追问")
        box.get_by_text("追问失败", exact=False).wait_for()
        assert ask.input_value() == "SYNTHETIC-QUESTION"
        click("发送追问")
        box.get_by_text("示例回答", exact=True).wait_for()
        ask.fill("再解释")
        click("发送追问")
        box.get_by_text("补充说明", exact=True).wait_for()
        assert "示例回答" in str(mock.call_args)
        answer("1")
        click("继续学习")
        answer("1/2")
        click("继续学习")
        box.get_by_label("本题答案").fill("PRIVATE-DRAFT")
        click("对照要点")
        assert "待自评" in box.inner_text()
        with p.expect_download() as event:
            p.locator("#exportTop").click()
        target = Path(tmp)/"review.html"
        event.value.save_as(target)
        html = target.read_text()
        for marker in ["synthetic-only-review", "PRIVATE-DRAFT", "SYNTHETIC-QUESTION", "示例回答"]:
            assert marker not in html, marker
        click("查看复盘")
        assert "已跳过" in box.inner_text() and "错 1 次" in box.inner_text()
        click("回到薄弱点")
        assert "卡方构造" in box.inner_text()
        answer("6")
        assert "估计均值" in box.inner_text()
        click("再练一道")
        answer("6")
        assert "答对 6" in box.inner_text()
        click("查看进度")
        click("重新选阶段")
        box.locator("select").last.select_option(index=1)
        click("模拟期末 · 混合卷")
        answer("0.5")
        assert "答对 1" in box.inner_text()
        requests = []
        p.on("request", lambda r: requests.append(r.url) if r.url.startswith("http") else None)
        p.context.set_offline(True)
        p.set_viewport_size({"width":390,"height":844})
        p.goto(target.as_uri())
        assert "答对 0" in box.inner_text()
        answer("0")
        click("继续学习")
        answer("1/4")
        assert "答对 2" in box.inner_text()
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.reload()
        assert "答对 0" in box.inner_text()
        with p.expect_download(timeout=30000) as again:
            p.locator("#exportTop").click()
        copy = Path(tmp)/"copy.html"
        again.value.save_as(copy)
        p.goto(copy.as_uri())
        assert "答对 0" in box.inner_text()
        assert not requests and not errors, (requests, errors)
        browser.close()
        print("PASS: review, errors, progress, mixed exam, mock chat, clean mobile offline export")
    finally:
        srv.should_exit = True
        thread.join(5)
