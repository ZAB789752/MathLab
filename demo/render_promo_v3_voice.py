import asyncio,json
from pathlib import Path
import edge_tts

# Short, natural commercial voice lines. Same story; varied narration tests.
segments=[
 (0.25,4.90,"公式不应该只躺在纸上。让数学，动起来。"),
 (5.10,12.20,"上传一张试卷，点开一道题。轻轻拖动参数，就能看到函数的变化。"),
 (12.50,20.15,"一次解决一个知识点。先把图形看懂，再自己做一道题。"),
 (20.50,28.00,"答错也没关系，看看错在哪。再练一道，理解之后再继续。"),
 (28.30,33.95,"学会了什么，哪里还需要复习？学习报告一目了然。"),
 (34.30,41.95,"导出HTML，学生离线也能练。老师还可以使用兼容的智能体技能包。"),
 (42.30,47.78,"MathLab，把数学变成实验。项目已经开源。")
]
voices={"yunyang":("zh-CN-YunyangNeural","-3%","-7Hz"),"yunjian":("zh-CN-YunjianNeural","-5%","-7Hz"),"xiaoxiao":("zh-CN-XiaoxiaoNeural","-5%","-14Hz")}
out=Path("voice");out.mkdir(exist_ok=True)
async def record(i,s,folder,voice,rate,pitch):
 for attempt in range(3):
  try:
   await asyncio.wait_for(edge_tts.Communicate(s[2],voice,rate=rate,pitch=pitch).save(str(folder/f"segment-{i}.mp3")),timeout=45)
   return
  except Exception:
   if attempt==2:raise
   await asyncio.sleep(2)
async def main():
 sem=asyncio.Semaphore(4)
 async def one(i,s,folder,voice,rate,pitch):
  async with sem: await record(i,s,folder,voice,rate,pitch)
 tasks=[]
 for tag,(voice,rate,pitch) in voices.items():
  folder=out/tag;folder.mkdir(exist_ok=True)
  manifest=[{"start":s,"end":e,"text":t,"filename":f"segment-{i}.mp3"} for i,(s,e,t) in enumerate(segments)]
  (folder/"narration.json").write_text(json.dumps({"voice":voice,"rate":rate,"pitch":pitch,"music":False,"segments":manifest},ensure_ascii=False,indent=2))
  tasks.extend(one(i,s,folder,voice,rate,pitch) for i,s in enumerate(segments))
 await asyncio.gather(*tasks)
asyncio.run(main())
