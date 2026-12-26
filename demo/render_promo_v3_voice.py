import asyncio,json,subprocess
from pathlib import Path
import edge_tts
segments=[
 (0.4,5.0,"MathLab，让试卷上的数学，真正动起来。"),
 (5.2,12.2,"导入试卷，按题解析。拖动参数，就能直观看到函数的变化。"),
 (12.5,20.2,"微课一次只讲一个知识点。先理解概念和图形，再独立作答。"),
 (20.5,28.0,"答错时，系统解释错因，并提供同类题补练。做对之后，再进入下一节。"),
 (28.3,34.0,"学习报告区分独立作答、补练通过和待复习内容。"),
 (34.3,42.0,"老师可导出 HTML 给学生离线练习，或在兼容的 Agent 中使用 Skill。"),
 (42.3,47.7,"MathLab 已开源，欢迎在 GitHub 上体验。")]
out=Path("voice");out.mkdir(exist_ok=True)
async def record(i,t):
 await asyncio.wait_for(edge_tts.Communicate(t,"zh-CN-XiaoxiaoNeural",rate="-3%").save(str(out/f"segment-{i}.mp3")),timeout=45)
async def main():
 await asyncio.gather(*(record(i,s[2]) for i,s in enumerate(segments)))
asyncio.run(main())
manifest=[{"start":s,"end":e,"text":t,"filename":f"segment-{i}.mp3"} for i,(s,e,t) in enumerate(segments)]
(out/"narration.json").write_text(json.dumps({"voice":"zh-CN-XiaoxiaoNeural","rate":"-3%","music":False,"segments":manifest},ensure_ascii=False,indent=2))
print((out/"narration.json").read_text())
