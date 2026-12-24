"""Run actual Chromium tests: python test_demo.py. Set CHROMIUM to custom executable path if needed."""
from pathlib import Path
import math,os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).parent
def launch(pw):
    opts=dict(headless=True,args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--disable-gpu'])
    if os.getenv('CHROMIUM'):opts['executable_path']=os.environ['CHROMIUM']
    return pw.chromium.launch(**opts)
def xy(page,angle):
    return page.evaluate("""(t)=>{const a=t*Math.PI/180,s=document.querySelector('#svg');let p=s.createSVGPoint();p.x=245+Math.sqrt(12)*Math.cos(a)*43;p.y=186-3*Math.sin(a)*43;let q=p.matrixTransform(s.getScreenCTM());return [q.x,q.y]}""",angle)
def check():
    with sync_playwright() as pw:
        browser=launch(pw)
        p=browser.new_page(viewport={'width':1366,'height':900})
        errors=[];p.on('pageerror',lambda e: errors.append(str(e)))
        p.goto((ROOT/'index.html').resolve().as_uri())
        assert p.locator('#area').inner_text()=='4.05'
        for deg in range(361):
            m=p.evaluate('(d)=>MathLab.model(d)',deg); B=m['B']
            assert abs(B['x']**2/12+B['y']**2/9-1)<1e-12
            independent=abs(3*(B['y']-3)+1.5*B['x'])/2
            assert abs(m['area']-independent)<1e-12
        for deg,area,slope in [(30,'0.00','未定义'),(90,'0.00','-0.50'),(270,'9.00','1.50'),(210,'9.00','0.50'),(330,'4.50','垂直')]:
            p.evaluate('(d)=>MathLab.set(d)',deg)
            assert p.locator('#area').inner_text()==area,(deg,p.locator('#area').inner_text())
            assert p.locator('#slope').inner_text()==slope,(deg,p.locator('#slope').inner_text())
        p.locator('#reset').click()
        p.mouse.move(*xy(p,145));p.mouse.down()
        for d in range(145,271,5):p.mouse.move(*xy(p,d))
        p.mouse.move(*xy(p,270));p.mouse.up()
        assert p.locator('#area').inner_text()=='9.00' and '命中' in p.locator('#goal').inner_text()
        p.locator('#hint').click()
        p.locator('#ans1').click();assert p.locator('#point').inner_text()=='(0.00, -3.00)'
        p.locator('#ans2').click();assert p.locator('#point').inner_text()=='(-3.00, -1.50)'
        p.locator('#solution summary').click();assert p.locator('#solution').get_attribute('open') is not None
        p.locator('#q2').click();assert '4√3' in p.locator('#followText').inner_text()
        p.locator('#reset').click();assert p.locator('#area').inner_text()=='4.05'
        mob=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        mob.on('pageerror',lambda e:errors.append(str(e)))
        mob.goto((ROOT/'index.html').resolve().as_uri())
        assert mob.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        mob.locator('#angle').fill('270');assert mob.locator('#area').inner_text()=='9.00'
        mob.locator('#hint').click();mob.locator('#ans2').click();assert mob.locator('#slope').inner_text()=='0.50'
        assert not errors,errors
        print('PASS: 361 point invariants, 5 edge/solution cases, real mouse drag, both candidates, reset, hints, offline follow-up, mobile responsive and slider; no JS exceptions')
        browser.close()
if __name__=='__main__':check()
