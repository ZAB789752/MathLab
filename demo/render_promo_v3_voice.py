import asyncio,json
from pathlib import Path
import edge_tts

# Short conversational clauses matched to the animation. No music.
segments=[
 (0.35,4.85,"数学，不只在纸上。让它真正动起来。",0),
 (5.15,7.80,"上传试卷，点开一道题。",0),
 (8.05,12.15,"拖动参数，函数就跟着变。",0),
 (12.50,15.75,"一次，只学一个知识点。",0),
 (16.05,20.15,"先看懂图形，再自己做一道题。",0),
 (20.50,23.90,"答错也没关系，看看错在哪。",0),
 (24.15,27.98,"再练一道，理解之后继续。",0),
 (28.35,33.85,"学会了什么，哪里还要复习？报告一目了然。",0),
 (34.35,38.35,"导出HTML，学生离线也能练。",0),
 (38.60,41.95,"老师也能用兼容的智能体技能包。",6),
 (42.30,47.55,"MathLab已经开源，来GitHub亲自试一试吧。",0)
]
out=Path("voice");out.mkdir(exist_ok=True)
voice="zh-CN-XiaoyiNeural"
async def record(i,s):
 for attempt in range(3):
  try:
   await asyncio.wait_for(edge_tts.Communicate(s[2],voice,rate=f"{s[3]:+d}%",pitch="-6Hz").save(str(out/f"segment-{i}.mp3")),timeout=45)
   return
  except Exception:
   if attempt==2:raise
   await asyncio.sleep(2)
async def main():
 sem=asyncio.Semaphore(4)
 async def one(i,s):
  async with sem: await record(i,s)
 await asyncio.gather(*(one(i,s) for i,s in enumerate(segments)))
asyncio.run(main())
manifest=[{"start":s,"end":e,"text":t,"filename":f"segment-{i}.mp3"} for i,(s,e,t,r) in enumerate(segments)]
(out/"narration.json").write_text(json.dumps({"voice":voice,"rate":"0% (+6% on one short line)","pitch":"-6Hz","music":False,"segments":manifest},ensure_ascii=False,indent=2))
print((out/"narration.json").read_text())
