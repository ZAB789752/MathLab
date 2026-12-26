import asyncio,json
from pathlib import Path
import edge_tts

# Timeline is keyed to actual 64-second V7 UI action boundaries.
segments=[
 (0.18,5.75,"数学不该只停留在纸上。MathLab，让公式动起来。"),
 (5.80,9.25,"上传一张试卷，就能按题解析。"),
 (9.30,16.25,"以这道高考题为例，拖动参数，看看函数曲线是怎样变化的。"),
 (16.30,20.85,"复习也一样。微课一次只讲一个知识点。"),
 (20.90,26.95,"拖动自由度，观察卡方曲线的变化。先理解图形，再去练习。"),
 (27.00,30.05,"先自己思考，再选择答案，提交。"),
 (30.10,33.65,"如果答错，系统会说明错在什么地方。"),
 (33.70,39.05,"接着练一道相似的题目。答对了，理解之后再继续。"),
 (39.10,46.55,"学习报告会记录哪些是独立做对的，哪些通过补练掌握，还有哪些需要复习。"),
 (46.60,49.75,"老师备课之后，点击导出HTML。"),
 (49.80,52.95,"学生在浏览器打开，离线也能练习。"),
 (53.00,57.95,"老师还可以在自己的兼容智能体里使用MathLab技能包。"),
 (58.00,63.85,"MathLab，把数学变成实验。项目已经开源，欢迎在GitHub体验。")
]
out=Path("voice");out.mkdir(exist_ok=True)
voice="zh-CN-XiaoxiaoNeural"; rate="-9%"; pitch="-12Hz"
async def record(i,s):
 for attempt in range(3):
  try:
   await asyncio.wait_for(edge_tts.Communicate(s[2],voice,rate=rate,pitch=pitch).save(str(out/f"segment-{i}.mp3")),timeout=45)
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
manifest=[{"start":s,"end":e,"text":t,"filename":f"segment-{i}.mp3"} for i,(s,e,t) in enumerate(segments)]
(out/"narration.json").write_text(json.dumps({"voice":voice,"rate":rate,"pitch":pitch,"music":False,"duration":64,"segments":manifest},ensure_ascii=False,indent=2))
