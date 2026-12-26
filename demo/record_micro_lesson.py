"""Record real MathLab browser interaction, with synced Mandarin captions and optional Edge TTS."""
import asyncio, json, os, sys, tempfile, time, threading, urllib.request, subprocess
from pathlib import Path
import uvicorn
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));import server
CAPTIONS=[
 'MathLab 新增微课学习模式。保留试卷解析，在同一个工作台里逐步学习。',
 '先看学习路线。每次只讲一个知识点，不提前展示后面练习的答案。',
 '拖动自由度，卡方分布曲线实时变化。公式和图形都可以操作。',
 '提交错误答案，系统会说明具体错因，而不是直接跳到下一关。',
 '点击补练一道同类题。这里输入七，答对后再进入下一节。',
 '继续学习 t 分布和 F 分布。没有作答的章节会标为待复习。',
 '综合计算支持数值填空。每题提交后，立即显示解题过程。',
 '最终学习报告记录真实作答，区分首次答对、补练与待复习。',
 '微课还能导出独立 HTML。离线打开即可反复练习，不需要 API 密钥。'
]

def run(cmd): subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
def duration(path):return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(path)],text=True))
async def speech(root):
 try: import edge_tts
 except ImportError:return False
 async def one(i,text):
  await asyncio.wait_for(edge_tts.Communicate(text,'zh-CN-YunxiNeural',rate='+5%').save(str(root/f'voice-{i}.mp3')),timeout=25)
 results=await asyncio.gather(*(one(i,v) for i,v in enumerate(CAPTIONS)),return_exceptions=True)
 ok=all(not isinstance(v,BaseException) for v in results)
 print('Edge TTS:', 'success' if ok else 'unavailable; captioned silent version')
 return ok

def main():
 output=ROOT/'demo'/'MathLab-MicroLesson.mp4'; report=ROOT/'demo'/'micro-lesson-recording.json'
 with tempfile.TemporaryDirectory(prefix='mathlab-video-') as name:
  work=Path(name); voiced=asyncio.run(speech(work)); lengths=[max(5,duration(work/f'voice-{i}.mp3')+1.1) if voiced else max(5,len(t)/5.5) for i,t in enumerate(CAPTIONS)]
  srv=uvicorn.Server(uvicorn.Config(server.app,host='127.0.0.1',port=8775,log_level='error'));t=threading.Thread(target=srv.run,daemon=True);t.start()
  try:
   for _ in range(60):
    try:urllib.request.urlopen('http://127.0.0.1:8775/api/status',timeout=1).close();break
    except Exception:time.sleep(.1)
   else:raise RuntimeError('server launch failed')
   with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM'),args=['--no-sandbox','--disable-dev-shm-usage']);ctx=browser.new_context(viewport={'width':1920,'height':1080},device_scale_factor=1,record_video_dir=str(work),record_video_size={'width':1920,'height':1080},accept_downloads=True);start=time.monotonic();p=ctx.new_page();video=p.video;errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.goto('http://127.0.0.1:8775/');p.locator('#lessonModeBtn').click();p.evaluate('''() => {const e=document.createElement('div');e.id='video-caption';Object.assign(e.style,{position:'fixed',bottom:'32px',left:'50%',transform:'translateX(-50%)',zIndex:'999',background:'#14233aee',color:'white',borderRadius:'16px',padding:'13px 28px',fontSize:'32px',fontWeight:'600',textAlign:'center',maxWidth:'1500px',width:'max-content',pointerEvents:'none',boxShadow:'0 6px 20px #0005'});document.body.append(e)}''');stamps=[]
    def shot(i,action):
     action();p.locator('#video-caption').evaluate('(el, text)=>el.textContent=text',CAPTIONS[i]);stamps.append(time.monotonic()-start);p.wait_for_timeout(lengths[i]*1000)
    def show(loc):loc.scroll_into_view_if_needed();p.wait_for_timeout(250)
    def setup():p.locator('#lessonDemo').click();p.locator('.lesson-plan').scroll_into_view_if_needed()
    def slider():
     w=p.locator('#lesson-step-1 .lesson-density');show(w);inp=w.locator('input').first;inp.fill('5');p.wait_for_timeout(350);inp.fill('16');p.wait_for_timeout(350);inp.fill('10')
    def wrong():
     s=p.locator('#lesson-step-1');show(s.locator('.lesson-quiz'));s.locator('.lesson-option input').nth(0).check();s.get_by_text('提交答案',exact=True).click();show(s.locator('.lesson-feedback'));assert s.get_by_text('✗ 这次不对').is_visible()
    def retry():
     s=p.locator('#lesson-step-1');s.get_by_text('补练一道同类题',exact=True).click();q=s.locator('.lesson-quiz').last;show(q);q.locator('.lesson-number').fill('7');q.get_by_text('提交答案',exact=True).click();show(q.locator('.lesson-feedback'));assert q.get_by_text('✓ 回答正确').is_visible()
    def tf():
     p.locator('#lesson-step-1').get_by_text('继续学习 →',exact=True).click();s=p.locator('#lesson-step-2');s.get_by_text('暂时跳过',exact=True).click();s.get_by_text('继续学习 →',exact=True).click();s=p.locator('#lesson-step-3');show(s.locator('.lesson-density'));s.locator('.lesson-density input').nth(1).fill('18');p.wait_for_timeout(700);s.locator('.lesson-option input').nth(0).check();s.get_by_text('提交答案',exact=True).click()
    def numeric():
     p.locator('#lesson-step-3').get_by_text('继续学习 →',exact=True).click();s=p.locator('#lesson-step-4');show(s.locator('.lesson-quiz'));s.locator('.lesson-number').fill('18');s.get_by_text('提交答案',exact=True).click();show(s.locator('.lesson-feedback'))
    def summary():
     p.locator('#lesson-step-4').get_by_text('继续学习 →',exact=True).click();s=p.locator('#lesson-step-5');s.locator('.lesson-option input').nth(2).check();s.get_by_text('提交答案',exact=True).click();s.get_by_text('查看学习报告',exact=True).click();show(p.locator('.lesson-summary'));assert '仍需复习' in p.locator('.lesson-summary').inner_text()
    def export():
     with p.expect_download(timeout=60000) as dl:p.locator('#exportTop').click()
     dl.value.save_as(work/'micro-course.html');assert 'const EXPORTED_PAPER={"lesson":' in (work/'micro-course.html').read_text();p.locator('#video-caption').evaluate('(el)=>el.style.bottom="32px"')
    for i,action in enumerate([lambda:None,setup,slider,wrong,retry,tf,numeric,summary,export]):shot(i,action)
    assert not errors,errors;ctx.close();raw=Path(video.path());browser.close()
   # Encode the actual browser recording. Voice segments are aligned to the corresponding captions.
   cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(raw)]
   if voiced:
    for i in range(len(CAPTIONS)):cmd+=['-i',str(work/f'voice-{i}.mp3')]
    filters=[];labels=[]
    for i,when in enumerate(stamps):
     label=f'a{i}';filters.append(f'[{i+1}:a]adelay={int(when*1000)}:all=1[{label}]');labels.append(f'[{label}]')
    cmd+=['-filter_complex',';'.join(filters)+';'+''.join(labels)+f'amix=inputs={len(labels)}:normalize=0,apad[voice]','-map','0:v','-map','[voice]','-c:a','aac','-b:a','112k','-shortest']
   else:cmd+=['-an']
   cmd+=['-c:v','libx264','-preset','fast','-crf','20','-r','30','-pix_fmt','yuv420p','-movflags','+faststart',str(output)];run(cmd)
   probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(output)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');assert v['width']==1920 and v['height']==1080 and duration(output)>30
   report.write_text(json.dumps({'duration_seconds':duration(output),'width':v['width'],'height':v['height'],'audio':'Edge TTS Mandarin' if voiced else 'No voice; burned Chinese subtitles','capture':'Real browser interactions; offline distribution sample; no paid API'},ensure_ascii=False,indent=2));print(report.read_text())
  finally:srv.should_exit=True;t.join(timeout=5)
if __name__=='__main__':main()
