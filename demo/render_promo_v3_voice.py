import asyncio,json
from pathlib import Path
import edge_tts

# Rephrased lines that exceeded their scene windows; keep deliberate speaking rate.
segments=[
 (0.18,5.75,"数学不该只停留在纸上。MathLab，让公式动起来。","-9%"),
 (5.80,9.25,"上传一张试卷，就能按题解析。","-12%"),
 (9.30,16.25,"以这道高考题为例，拖动参数，看看函数曲线是怎样变化的。","-16%"),
 (16.30,20.85,"复习也一样。微课一次只讲一个知识点。","-9%"),
 (20.90,26.95,"拖动自由度，观察卡方曲线。先把图形看懂，再去练习。","-9%"),
 (27.00,30.05,"试着独立作答，再提交。","-12%"),
 (30.10,33.65,"答错了？系统解释具体错因。","-10%"),
 (33.70,39.05,"接着练一道相似的题目。答对了，理解之后再继续。","-9%"),
 (39.10,46.55,"学习报告会记录哪些是独立做对的，哪些通过补练掌握，还有哪些需要复习。","-9%"),
 (46.60,49.75,"一键导出HTML微课。","-12%"),
 (49.80,52.95,"浏览器打开，离线也能练习。","-10%"),
 (53.00,57.95,"兼容的智能体，也可以用这个微课技能包。","-10%"),
 (58.00,63.85,"MathLab，把数学变成实验。项目已开源，欢迎体验。","-9%")
]
out=Path("voice");out.mkdir(exist_ok=True)
voice="zh-CN-XiaoxiaoNeural";pitch="-12Hz"
async def record(i,s):
 for attempt in range(3):
  try:
   await asyncio.wait_for(edge_tts.Communicate(s[2],voice,rate=s[3],pitch=pitch).save(str(out/f"segment-{i}.mp3")),timeout=45)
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
manifest=[{"start":s,"end":e,"text":t,"filename":f"segment-{i}.mp3","rate":r} for i,(s,e,t,r) in enumerate(segments)]
(out/"narration.json").write_text(json.dumps({"voice":voice,"rate":"-9% to -16%","pitch":pitch,"music":False,"duration":64,"segments":manifest},ensure_ascii=False,indent=2))
