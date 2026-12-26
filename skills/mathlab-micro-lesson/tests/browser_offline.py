"""Optional real-browser acceptance (Playwright/Chromium only for testing, not building).
Build a fresh HTML in a temporary directory, open in an offline context, and
exercise actual page controls. Never calls a model or external server.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d:
    output = Path(d) / 'lesson.html'
    subprocess.run([sys.executable, str(ROOT/'scripts/build_lesson.py'), str(ROOT/'references/example-course.json'), str(output)], check=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.getenv('CHROMIUM'), args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
        ctx = browser.new_context(offline=True, viewport={'width':1400,'height':950}, accept_downloads=True)
        errors, requests = [], []
        page = ctx.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: requests.append(r.url))
        page.goto(output.as_uri())
        page.locator('.lesson-step').first.wait_for()
        assert page.locator('.lesson-step').count()==1
        assert page.locator('.lesson-step .katex').count()>0
        assert not page.locator('#lessonGenerate').is_visible()
        assert '待核对' in page.locator('.lesson-plan').inner_text()
        assert page.get_by_text('提交答案',exact=True).is_disabled()
        # Interactive density graph responds to the df slider, before submitting the question.
        page.locator('.lesson-density input').fill('12')
        assert '12' in page.locator('.lesson-density .readout').inner_text()
        s=page.locator('#lesson-step-1')
        s.locator('.lesson-option input').nth(0).check();s.get_by_text('提交答案',exact=True).click()
        assert s.get_by_text('✗ 这次不对').is_visible()
        s.get_by_text('补练一道同类题',exact=True).click();q=s.locator('.lesson-quiz').last
        q.locator('.lesson-number').fill('14');q.get_by_text('提交答案',exact=True).click()
        assert q.get_by_text('✓ 回答正确').is_visible()
        q.get_by_text('继续学习 →',exact=True).click()
        s=page.locator('#lesson-step-2');s.get_by_text('暂时跳过',exact=True).click();s.get_by_text('继续学习 →',exact=True).click()
        s=page.locator('#lesson-step-3');s.locator('.lesson-option input').nth(0).check();s.get_by_text('提交答案',exact=True).click();s.get_by_text('查看学习报告',exact=True).click()
        assert '仍需复习' in page.locator('.lesson-summary').inner_text()
        assert '已完成 3/3 · 答对 2 · 首次答对 1' in page.locator('#lessonProgressText').inner_text()
        assert not [r for r in requests if r.startswith(('http://','https://'))], requests
        # Already exported HTML can still be exported again (no provider or history needed).
        with page.expect_download(timeout=60000) as dl:page.locator('#exportTop').click()
        reexport = Path(d)/'lesson-reexport.html';dl.value.save_as(reexport)
        new_page = ctx.new_page();new_page.on('pageerror',lambda e: errors.append(str(e)))
        new_page.goto(reexport.as_uri());new_page.locator('.lesson-step').first.wait_for()
        assert new_page.locator('.lesson-step .katex').count()>0
        phone = browser.new_context(offline=True,viewport={'width':390,'height':844},is_mobile=True,has_touch=True).new_page()
        phone.on('pageerror',lambda e:errors.append(str(e)));phone.goto(output.as_uri());phone.locator('.lesson-step').first.wait_for();assert phone.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        assert not errors, errors
        browser.close()
        print('PASS: standalone offline HTML, KaTeX, interactive sliders, choice/numeric, wrong/retry/skip, final report, re-export, mobile; zero HTTP requests.')
