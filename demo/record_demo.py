"""Capture live Chromium frames using CDP while performing real mouse/scroll actions."""
from pathlib import Path
import math,os,time,base64,subprocess
from playwright.sync_api import sync_playwright
from test_demo import launch,xy
ROOT=Path(__file__).parent
tmp=ROOT/'recording';tmp.mkdir(exist_ok=True)
frames=[]
with sync_playwright() as pw:
 b=launch(pw)
 p=b.new_page(viewport={'width':1366,'height':900})
 p.goto((ROOT/'index.html').resolve().as_uri())
 p.evaluate("""()=>{const c=document.querySelector('#cursor');document.addEventListener('mousemove',e=>{c.classList.add('on');c.style.left=e.clientX+'px';c.style.top=e.clientY+'px'});document.addEventListener('mousedown',()=>c.classList.add('down'));document.addEventListener('mouseup',()=>c.classList.remove('down'));}""")
 s=p.context.new_cdp_session(p)
 start=time.monotonic()
 def handle(frame):
  dest=tmp/f'frame{len(frames):05d}.jpg';dest.write_bytes(base64.b64decode(frame['data']))
  frames.append((dest,time.monotonic()-start))
  s.send('Page.screencastFrameAck',{'sessionId':frame['sessionId']})
 s.on('Page.screencastFrame',handle);s.send('Page.startScreencast',{'format':'jpeg','quality':90,'maxWidth':1366,'maxHeight':900,'everyNthFrame':1})
 p.wait_for_timeout(2500)
 p.mouse.move(*xy(p,145),steps=14);p.wait_for_timeout(700);p.mouse.down()
 for deg in range(145,260,2):
  p.mouse.move(*xy(p,deg));p.wait_for_timeout(75)
 p.mouse.move(*xy(p,270));p.mouse.up();p.wait_for_timeout(2100)
 def click(sel,delay=1500):
  loc=p.locator(sel);loc.scroll_into_view_if_needed();box=loc.bounding_box();p.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2,steps=12);p.wait_for_timeout(350);p.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2);p.wait_for_timeout(delay)
 click('#hint',2600)
 click('#ans2',2200)
 click('#ans1',2100)
 click('#reset',1200)
 click('#ans2',1800)
 p.mouse.wheel(0,585);p.wait_for_timeout(1200)
 click('#solution summary',1500)
 p.mouse.wheel(0,300);p.wait_for_timeout(3500)
 click('#q2',2700)
 p.wait_for_timeout(500)
 end=time.monotonic()-start;s.send('Page.stopScreencast');b.close()
assert len(frames)>40,len(frames)
manifest=tmp/'frame_list.txt'
with manifest.open('w') as f:
 for i,(path,t) in enumerate(frames):
  duration=(frames[i+1][1] if i<len(frames)-1 else end)-t
  f.write(f"file '{path.name}'\nduration {max(duration,.025):.6f}\n")
 f.write(f"file '{frames[-1][0].name}'\n")
print('Captured',len(frames),'actual browser frames, elapsed',round(end,2))
subprocess.run(['ffmpeg','-hide_banner','-loglevel','warning','-y','-f','concat','-safe','0','-i',str(manifest),'-vf','fps=25,scale=1280:-2','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(ROOT/'MathLab_圆锥曲线实测录屏.mp4')],check=True)
