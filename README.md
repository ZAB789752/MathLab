<p align="center"><img src="assets/MathLab.svg" width="104" alt="MathLab logo"></p>

# MathLab · 理科互动试卷 Agent（v0.6.0 · 对话复习、微课与多模态试卷工作台）

在同一个工作台里导入试卷、逐题学习、操作图形和追问。也可以直接打开微课，或在「对话复习」里练习概率论与数理统计。

### v0.6.0 更新

- 新增七题概率论训练，支持分数和百分数判等、错题补练、简答自评与混合模拟卷。教师可导出不含作答记录的单文件 HTML。
- 修正概率为 1 的事件判断和极小二项概率的显示，保留有题号及正文的短 PDF 题页。
- 模型返回空候选时保留已提取的原题。鉴权、余额或限流错误会停止后续批次，多模态解析明确列出未处理的页和分段。

## Demo / 项目演示

**MathLab** is an experimental, local-first science learning workbench: import a paper, use multimodal model structured output, and explore deterministic, interactive diagrams inside a conversation. No arbitrary AI-generated JavaScript is executed. Model responses may be incorrect; the challenge demo is manually verified.

[Download the standalone interactive challenge (HTML)](demo/Challenge.html) · [中文导出说明](docs/V043_CHALLENGE.md)

## 演示视频

[高清微课互动演示（1080p / 30fps，中文配音与字幕）](demo/MathLab-MicroLesson.mp4)：真实录制卡方、t、F 微课的交互曲线、答错反馈、补练、数值题、学习报告与 HTML 导出，81 秒，不消耗真实模型额度。

[高清压轴函数演示（1080p MP4，含同步中文字幕）](demo/MathLab-Demo.mp4)：2024 新课标Ⅰ卷第18题，展示导数、对称、参数临界值、分步证明和 HTML 导出。该题为题意转述与人工校算离线示例，非实时模型回包。中文旁白使用 Edge TTS（AI 合成语音）。真实 API 联调另见 [第16题报告](docs/V041_LIVE_TEST.md)。

## 先试用

- 双击项目内 `static/index.html`（或单独交付的 HTML 体验版）。本地 KaTeX 排版，无需运行 CDN 脚本。支持 5 道自编高中数学题、1 道人工校算压轴函数真题示例及 7 道自编高中化学题的动态组件，完全离线，不消耗 Token。
- 如需导入实际的 PDF / DOCX 或连接模型，按以下说明启动本地服务。
- 自编试卷位于 `examples/`，PDF、DOCX 和 TXT 均可用来测试完整上传链路。

## 对话复习与考试训练

启动本地服务后，打开顶部 **对话复习**。内置概率论与数理统计练习，无需上传教材或配置模型。

1. 选择基础、复习或模拟期末，再选标准或进阶。基础先给讲解图，复习按主题推进，模拟期末混排计算与简答。进阶调整区间分母、样本量和标准误。
2. 试试第一题填 1，观察密度与单点概率的区别。把单位区间窗口拖至零，点「再练一道」。独立同分布的连续变量可用单位正方形理解次序对称性。卡方、t、F 题复用微课自由度滑块。
3. 整数、小数、分数和百分数按精确有理数比较，例如 0.5、2/4、50% 等价。请直接填数值，不解析表达式。简答提交后对照要点自评或交老师复核。跳过不计答对，复盘可回到薄弱点，错题原因提示仅供复查。
4. 「回顾一下」使用本地解释。自由文字追问需先设置模型，发送本题和最近的追问上下文，可能计费。自动批改不会上传作答。切题清空追问上下文。
5. 本地工作台用当前标签页的 sessionStorage 保留题目编号、练习轮次与结果摘要。刷新后再点「对话复习」继续。原始答案、简答草稿和追问不持久化。「查看进度 → 重新选阶段」清除本轮进度。
6. 教师开始训练后点顶部 HTML 导出，单文件保留阶段和难度，学生从第一题开始，刷新重置。离线支持答题、交互图、补练与复盘，不含在线 AI。原 portable Skill 仍按原课程格式生成独立微课。

运行 `python tests/browser_review.py` 可通过 Chromium 验证交互、模拟模型错误和离线导出。浏览器路径可用 CHROMIUM 指定。

## v0.5 微课学习（Generative UI）

切换工作台顶部「微课学习」：

- **离线体验**：点击“三大统计分布”，从卡方、t、F 到数值计算，依次完成五个小节。卡方、t、F 的概率密度图可以调整自由度；公式与曲线由确定性代码计算。无需账号、API 或网络。
- **自由主题**：启动本地服务、应用已有 DeepSeek / Qwen 等供应商配置，输入数学知识点与学习程度，点击「生成我的微课」。一次模型请求生成 3–6 个小节、选择/数值填空、逐项反馈及同类补练。每个小节遇到困惑也可主动追问（额外模型请求）。界面显示模型报告的 Token 用量；没有自动重试付费请求。
- **闯关学习**：不提前展示答卷；提交后展示错因、解法，答错可补练，跳过及补练未答对均计为待复习。学习报告按实测作答记录计数；首次独立答对与提示/补练后答对区分。模型课程标记待核对，评分使用其返回答案，不能保证模型题目绝对正确。
- **导出 HTML**：老师备课后可导出当前微课及其交互和练习，直接将单个 HTML 文件发给学生；学生打开即从第一节开始学习，无需注册、联网、API Key 或安装 MathLab；不包含 API Key、个人作答记录、追问历史或其他试卷。导出整卷原功能保留。工作台刷新不会持久化微课会话。

[微课协议、验证与已知限制](docs/V050_MICRO_LESSONS.md) · [源码工作台](static/index.html)

## MathLab Skill：使用你自己的 Agent 生成微课

[下载完整 Skill ZIP](skills/mathlab-micro-lesson.zip) · [单文件微课示例 HTML](skills/MathLab-微课体验-v0.5.0.html)

老师也可以不部署 MathLab、不申请新的 API Key，而将 [MathLab 微课 Skill](skills/mathlab-micro-lesson/SKILL.md) 整个文件夹交给支持 Agent Skills 和 Python/文件工具的助手。Agent 使用自身模型额度，生成受限课程 JSON，离线构建器将其渲染成单个可交互 HTML；不使用 MathLab 的额外在线服务。教师应该先核对题目、答案、图形，再把 HTML 发给学生练习。学生无需账号、API Key、服务器或联网。

示例指令：

> 使用 MathLab Micro Lesson Skill，为普通本科期末复习生成「卡方、t、F 三大统计分布」微课。每次一个知识点，先让我作答，再显示错因、补练或下一关。最终生成可离线打开的 HTML，供学生学习。

如果助手没有原生 Skill 安装功能，但具备文件访问及 Python 执行能力，也可以让它阅读该文件夹的 `SKILL.md` 并运行构建器；普通纯文本聊天只能生成结构化课程数据，不能保证直接执行/交付成品。详细说明见 Skill 本身。

## Windows 本地启动

需要 Python 3.10+，建议用 Python 3.12。解压源码包，在 PowerShell 进入项目目录：

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

浏览器打开 `http://127.0.0.1:8765`。选择顶部的数学或化学栏目，再点击“导入试卷”，选择对应 `examples/数学示例试卷.docx` 或 `examples/化学示例试卷.docx`（也可用 PDF/TXT），即可看到相应的互动解析；示例不需要模型。不同学科的试卷在当前页面内分别缓存，刷新不保留。

macOS / Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server.py
```

## 接入 AI（可选）

### 工作台里的供应商选择

启动本地服务后，展开“模型供应商”：

- **DeepSeek Flash**：模型 `deepseek-flash`，官方 `https://api.deepseek.com`。用户填写自己的 DeepSeek API Key。[官方图像输入文档](https://api-docs.deepseek.com/guides/vision/)。现行 `deepseek-v4-pro` 不是视觉选择项。
- **千问AI平台 DeepSeek V4.1 Flash**：模型 `deepseek-v4.1-flash`，北京按量付费接口默认为 `https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1`，使用平台的 API Key，不是 DeepSeek 官网 Key。视觉与结构化输出见[官方模型文档](https://platform.qianwenai.com/docs/models/deepseek-v4-1-flash)。已对 2024 新课标Ⅰ卷数学第16题进行一次真实 API 联调，见 [联调记录](docs/V041_LIVE_TEST.md)。
- **Qwen3-VL-Plus**：模型 `qwen3-vl-plus`。用户填写百炼 API Key 与**对应工作区**官方 Base URL，以 `/compatible-mode/v1` 结尾；相关信息可从控制台复制。[官方 OpenAI 兼容视觉 API](https://www.alibabacloud.com/help/en/model-studio/qwen-vl-compatible-with-openai)。旧区域地址仅当控制台仍提供时使用。JSON 模式使用非思考模式；真实账号可用性以供应商为准。
- **现有 .env / 离线**：兼容已有本机代码与离线示例。用户只在自己的本地工作台填写密钥，不需要把 API Key 发到聊天，不储存到浏览器持久化存储或项目文件。刷新后需重新填写。

点击应用选择并上传。这只是在当前页面配置请求，不会主动调用 API 验证或扣费；首次实际导入/微课生成/追问才向供应商发送内容。用户必须自己取得供应商 API Key 和合法额度，ChatGPT 会员不能直接替代第三方 API 费用。

### 自定义本地配置（保留兼容性）

复制 `.env.example` 为 `.env`，填写自己的兼容接口：

```dotenv
MATH_API_BASE=https://你的供应商接口地址/v1
MATH_API_KEY=你的密钥
MATH_MODEL=你的模型名称
MATH_VISION=1
PORT=8765
```

重启服务并选“现有 .env”。如模型支持图像输入，勾选多模态直接解题。该选项需要 OpenAI 兼容 Chat Completions 接口；兼容性取决于实际模型。文字模式仍可无模型提取支持格式的题号，非示例题不伪造答案。

### 端到端多模态解析（v0.4）

- 上传 PDF 或图片，服务把题目页转成图像，直接让模型**一次**返回题号、原题文字、解题步骤、答案、组件参数与原卷图像引用。未设置独立 OCR 阶段。长图自动分段，短卷（最多 6 个图像视图）一次模型调用；更长的卷按 4 个核心视图分批，前后相邻页作为上下文。每批直接解题，不另调用 OCR 模型。不承诺跨多页的大题完整识别。
- 每个题目显示原卷页图，可以核对条件、修正题干并重新解析；文字和图形由同一新结果替换，追问可携带该题原卷图像。
- 可填写连续 PDF 页范围（如 `1-8`，只选题目部分避免把答案或附录发给模型）。文字层 PDF 最多 30 页，视觉模式最多 20 个原始页面、25 个图像视图、15 MB 上传、40 道主问题。Word 多模态依赖本机 LibreOffice 转成 PDF；没有时请先在 Word 另存为 PDF。TXT 沿用文本流程。旧 `.doc` 不支持。
- 若最高输出长度超限、网络/API 错误、题号或引用不合法、关键条件不清楚，返回明确提示或保留已成功部分，而不是伪造解答。当前不自动重试付费请求，界面显示供应商返回的 Token 用量、请求次数（缺失用量会标注，不能视为零成本）。

**隐私与费用：** 本机运行，不上传到 MathLab 第三方服务、不保存试卷或密钥至公共服务器；但配置外部模型后，解析/追问所需文档内容会发送给对应提供商，可能产生费用。不要输入含学生姓名等不必要的敏感信息。默认只监听 localhost；没有用户鉴权，勿直接开放到公网。

## 原型已经实现

- 数学支持 6 种组件：椭圆焦点距离、二次函数、抛物线切线、圆的弦长、二项分布，以及对数三次函数的参数、导数和中心对称探索（精确函数族）。
- 化学新增 7 种确定性预设组件：理想强酸碱 pH 曲线、理想 A⇌B 平衡、三种分子构型、氧化物配平、概念性分离流程、三种有机物官能团、假想速率数据。仅这些模型支持真实交互；复杂工艺、实验步骤、晶胞、合成路线和多重平衡暂时不自动可视化。
- 顶部“导出 HTML”保存当前题目、推导和交互（包含当前原卷图像如有）；本地服务模式打包 KaTeX 及字体。无需服务、网络或 API Key 即可打开；不导出密钥、其他试卷或实时追问历史。直接 file:// 打开的原型可能无法读取相邻字体文件，导出时退回纯文本数学。
- 滑块实时计算并重置，计算不消耗 Token；学科切换改变解题提示及允许的组件类型。
- 试卷原题、题号目录、组件卡片、提示、分步解析与答案、题目关联追问，同一个聊天工作台内呈现。
- 响应式桌面/手机布局；会话在当前页面内保持，刷新不会保留上传内容。
- FastAPI：本地 PDF、DOCX、TXT 提取，选配视觉识别，严格 JSON 形状校验，题目 ID 对齐，部分失败保留原题。
- AI 生成的解析明确标为“待核对”；已有示例的答案单独人工校算。图形由确定性代码计算，不动态运行 AI 生成的 JS/HTML。

## 既有文字模式架构（视觉模式使用上文直接解析）

```
文件导入（PDF / DOCX / TXT / Image）
    ↓
文本/公式识别 → 按题号拆分 → 题目队列
    ↓
Agent（可替换 LLM）逐批分析、生成 JSON
    ↓
校验题号、组件类型与参数 → Question 状态
    ↓
Chat 前端按题号渲染 → 数学组件库 ← 学生拖动滑块
    ↓
当前题目 + 最近对话 → 模型继续答疑
```

`server.py` 中的 `WIDGETS` 与 `validate_widget` 定义组件协议。前端 `widget()` 和 `draw()` 实现渲染及确定性计算；化学已经沿用这套协议，后续物理也可复用。先不引入 RAG；若需要教材、真题和知识库检索，再增加检索层。

### 示例（模型输出的组件描述）

```json
{
  "type": "ellipse",
  "params": {"a": 5, "b": 4}
}
```

前端根据参数绘制可交互椭圆；不接受模型生成的任意脚本。有限组件无法覆盖所有题型，未知类型会退回文字解析，避免强行套用错误模型。

## 测试

```bash
python -m pip install httpx
python -m unittest discover -s tests -v
node tests/ui_logic_test.cjs
```

v0.5 本地回归：48 个 Python 单元/API 测试、79 项 JS 逻辑检查（含33项微课状态、密度曲线和评分验证）。浏览器验收脚本 `tests/browser_lesson.py` 覆盖五关、补练、跳过、模式切换、导出与移动端；GitHub Actions 已通过桌面/移动端 Chromium 验收及原压轴交互回归；自由主题的真实模型联调仍待验证。

另附 Chromium 端到端测试：`python tests/browser_test.py`（需先 `python -m pip install playwright` 与 `python -m playwright install chromium`）。内含详细数学、化学控制测试 `tests/browser_live.py` 和 `tests/browser_chem_live.py`，使用环境变量 `CHROMIUM` 指定 Chromium 可执行文件。

v0.4.3 回归：39 个 Python 单元/API 测试、46 项 JS 逻辑检查、压轴函数真实浏览器和独立 HTML 离线验证；此前 v0.4.2 的数学与化学真实 Chromium 桌面/手机操作和示例上传测试全部通过。使用 13 个公开历史考试 PDF 文件进行真实整卷上传：7 份可读文字版完整识别 135 个主题号，另 6 份扫描版正确返回需启用视觉识别的提示。整卷真实模型和视觉 OCR 准确率尚未验证，因此没有验证整卷答案正确率、公式与图形的完整还原、自动组件匹配准确率。详细的 v0.3 原始记录见 [真题测试报告](docs/REAL_PAPER_TESTS.md)，新增多模态流程测试见 [v0.4 验证报告](docs/V04_TESTS.md)。

[单题圆锥曲线互动演示](demo/index.html) 为独立离线示例，使用确定性计算；并不代表整卷 Agent 可以自动生成这种深度定制的界面。

## 下一阶段（建议）

1. 扩大真实 DeepSeek/Qwen API 对照测试，对同一真题做输出/正确性/耗时/Token 对比，核对图像题意、答案与组件匹配。
2. 根据真实模型测试引入可组合的图形原语、SymPy/守恒校验；不能完全验证的答案明确标注。
3. 支持流式逐题展示、失败批次点选重试、会话或试卷状态保存和用户逐题标记（不要自动重复付费）。
4. 让高中化学老师在真题中挑出最值得交互化的题目；优先覆盖多小问、工艺与实验、平衡与数据、物质结构和有机，而不是追求组件数量。物理与账号/付费系统以后再考虑。
5. 参考同目录《化学题型调研与教师试用.md》，先记录原题识别与教学正确性反馈。

> 这是可运行的 MVP 源码，不是已完成商业产品。交互界面给出数学直觉，严谨的结论仍需要推导、定理与正确的原题条件。

## 许可证与试卷来源

原创源码与自编示例以 MIT 许可提供。随附 KaTeX 0.19.1 的分发文件及其 MIT 许可证位于 `static/vendor/katex/`；其他 Python 依赖适用各自许可证。演示视频使用 AI 合成配音和少量公开原题作说明，不属于 MIT 源码授权范围。第三方考试试题、原卷、图形和答案的权利属于各自权利人；MIT 不覆盖第三方考试材料。外部真题 PDF 不随仓库提供，测试报告保留公开来源链接。

## v0.4.3 压轴函数挑战与导出

[第18题来源、完整证明及验证记录](docs/V043_CHALLENGE.md)。

## 从选中的试卷题开始学习

运行 `python server.py`，打开终端打印的地址，在数学试卷模式上传 [原创练习](examples/study.txt)。不配置模型即可体验。第 2 题点「从这题开始」，选「先做」输入 0.4，或「直接看解析」。解析下方有明确标注的改编补练（0.3）。下一题缺少独立性，提示信息不足。窗口保留卷名、题号、题干和已有来源图像。

- 数学与化学题均可逐题自练。无解析时只提供草稿，有解析时可对照。AI 解析仍需核对。
- 仅数学文字导入中符合示例句式的概率题支持本地自动判分（概率为 0、1 或最多六位小数，绝对误差 1e-8）。补练为固定例题，相同参数不再重复。其他表述、识图和开放题不保证自动识别缺失条件。原有模型导入设置仍然有效。
- 只记录本页本题是否提交过数字或打开过解析。首次答对也不推断掌握。草稿切题即清空，刷新、重新导入或打开导出文件重新计次。导出包含题目与答案，不含作答记录。
- 回归命令为 `python -m unittest discover -s tests`、`node tests/ui_logic_test.cjs` 和 `python tests/browser_study.py`（另装 Playwright 与 Chromium）。浏览器测试上传 TXT、操作题卡，并断网加载下载的 HTML 内容。
