# MathLab v0.5.0 · 微课学习模式

## 用户路径

在原工作台选择「微课学习」，输入数学主题与程度，或打开离线三大统计分布课。课程显示路线，逐节呈现；学生操作曲线、提交选择题/数值填空、查看反馈、选择补练或下一关。所有学习阶段在同一页面连续出现。试卷模式不改动原有题目及追问逻辑。

## 架构

```
topic + level + 已选供应商 → POST /api/lesson
           ↓
同一次 JSON 模型调用 → lesson.validate_course → 有界安全数据
           ↓
固定教材卡 / 选择题 / 数值题 / 白名单图形渲染
           ↓
浏览器本地评分 → 错因反馈 / 同类题 → 下一节 → 学习报告
```

- 每节 lesson 有 `title`、`concept`、`explanation`、`widget`、`quiz`、`retry`；最多6节。选择题为2–6个互异选项、一个有效的整数下标、每项反馈及提示；数值题接受有限数字、非负绝对容差。补练题必须不同于主练习。
- JSON 不执行任意脚本，文本通过 DOM 文本节点与 KaTeX 安全模式；未知/不匹配的图形退回纯文本，允许的 `distribution_pdf` 采用整数自由度3–30。
- 本地会话记录作答次数、对错、是否使用提示、跳过；首次独立答对和补练答对分别统计，不把完成率等同于掌握度。备用题与反馈在计划生成时一起产生，点选评分、补练、下一关不需要另付模型费用。
- AI 课程题目及参考答案仍需核验。当前数值题只支持十进制整数/小数/科学计数法，不作任意符号等价判定；语义或开放题以后再研究。
- 可从已有供应商发起可选追问；不会自动发送作答记录或发起收费请求。使用原项目的请求级配置和 Token 统计；API Key 不持久化。导出只含当前课程数据、不含作答、密钥或其他试卷；内置课程离线可反复练习。
- 微课独立于试卷模式，当前会话保留，刷新不保留；还未实现跨设备同步、持久错题库或长程自适应。学习报告是作答统计，不是正式能力认证。

## 验证

- `python -m unittest discover -s tests -v`: 48 tests, including malformed lesson/quiz rejection, widget allowlist, duplicate remedial question rejection, offline and mocked model API, request accounting and no key in output.
- `node tests/ui_logic_test.cjs`: 79 checks, including numerical density integration, t symmetry, answer validation, wrong → distinct retry, skip, navigation, mode state, original paper/math/chemistry regressions.
- `tests/browser_lesson.py`: actual Chromium end-to-end test script (install Playwright and its Chromium or set CHROMIUM). It checks desktop/mobile, UI mode switch, failed attempts, remedial grading, progress, export with embedded local fonts, offline replay, simulated provider response. Local Chromium executable was unavailable; the [GitHub Actions run](https://github.com/ZAB789752/MathLab/actions/runs/51912182096) subsequently passed both the original challenge and micro-course end-to-end browser tests. Paid provider generation remains unverified. No live API credits were consumed for the update.
