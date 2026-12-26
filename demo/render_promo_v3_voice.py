import asyncio,json,subprocess
from pathlib import Path
import edge_tts
segments=[
 (0.4,5.0,"MathLab，让试卷上的数学，真正动起来。"),
 (5.2,12.2,"上传试卷后，按题解析。以这道新高考导数题为例，拖动参数，就能观察函数图像的变化。"),
 (12.5,20.2,"想系统学习？微课模式一次只讲一个知识点。先理解概念和图形，再独立作答。"),
 (20.5,28.0,"答错时，系统解释错因，并提供同类题补练。做对之后，再进入下一节。"),
 (28.3,34.0,"结束学习后，报告会区分独立作答、补练通过和待复习内容。"),
 (34.3,42.0,"老师还能导出独立 HTML，发给学生离线交互练习，或者把 Skill 用在兼容的 Agent 中。"),
 (42.3,47.7,"MathLab 已开源，欢迎在 GitHub 上体验。")]
out=Path("voice");out.mkdir(exist_ok=True)
async def record(i,t):
 await asyncio.wait_for(edge_tts.Communicate(t,"zh-CN-XiaoxiaoNeural",rate="-3%").save(str(out/f"segment-{i}.mp3")),timeout=45)
async def main():
 await asyncio.gather(*(record(i,s[2]) for i,s in enumerate(segments)))
asyncio.run(main())
cmd=["ffmpeg","-hide_banner","-loglevel","error","-y"]
filters=[];ls=[];manifest=[]
for i,(start,end,txt) in enumerate(segments):
 path=out/f"segment-{i}.mp3"
 dur=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(path)],text=True))
 ratio=max(1,dur/(end-start-.05))
 cmd+=["-i",str(path)]
 tag=f"a{i}";filters.append(f"[{i}:a]atempo={ratio:.5f},aformat=sample_rates=48000:channel_layouts=mono,adelay={int(start*1000)}:all=1[{tag}]");ls.append(f"[{tag}]")
 manifest.append({"start":start,"end":end,"text":txt,"raw_duration":dur,"tempo":ratio})
cmd+=["-filter_complex",";".join(filters)+";"+"".join(ls)+f"amix=inputs={len(ls)}:normalize=0,apad[out]","-map","[out]","-t","48","-c:a","aac","-b:a","160k",str(out/"narration.m4a")]
subprocess.run(cmd,check=True)
(out/"narration.json").write_text(json.dumps({"voice":"zh-CN-XiaoxiaoNeural","rate":"-3%","music":False,"segments":manifest},ensure_ascii=False,indent=2))
print((out/"narration.json").read_text())
