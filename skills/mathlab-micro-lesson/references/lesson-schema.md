# MathLab micro-lesson JSON (v0.5)

Write one JSON object with `title` (nonempty string, ≤100 characters), `steps` (3–6 objects). Model output is data, never code. Use standard JSON (no code fences, comments, duplicate keys, `NaN`, or `Infinity`). The builder constructs IDs and the review status; do not generate or edit them in the JSON.

## Step object

| Field | Type/meaning |
|---|---|
| `title` | Short step title, ≤100 chars |
| `concept` | Precise knowledge point, ≤100 chars |
| `explanation` | Focused explanation (prefer ~120–250 Chinese characters or equivalent, ≤2000 chars), definitions and assumptions; do not disclose the exercise answer |
| `widget` | One supported mathematical widget; `null` if there is no matching model |
| `quiz` | One choice or numeric practice question |
| `retry` | A *different* practice question for the same concept at a similar difficulty |

Plain text is rendered as text, not Markdown or HTML. Inline math delimiters are `\(...\)` and display math `\[...\]`; in actual JSON escape backslashes, e.g. `"\\(x^2\\)"`. Unicode math also works. Newlines in strings use `\n`.

## Choice quiz

```json
{
  "type": "choice",
  "prompt": "若 X ∼ χ²(6)，E(X) 等于多少？",
  "options": ["3", "6", "12", "36"],
  "correct": 1,
  "feedback": ["这是自由度的一半，不是期望。", "正确，卡方分布期望等于自由度。", "12 是方差，不是期望。", "不要把自由度平方。"],
  "hint": "想想 χ²(k) 的期望与 k 的关系。",
  "explanation": "E(X)=k=6；方差 Var(X)=2k=12。"
}
```

`options`: 2–6 distinct strings (≤300 chars each). `correct`: exactly one zero-based integer index. `feedback`: same length/order as options, each nonempty (≤600 chars), including explanation of the correct choice. `prompt`, `hint`, `explanation`: each nonempty ≤1200 chars. Avoid nearly synonymous options; vary the correct position.

## Numeric quiz

```json
{
  "type": "numeric",
  "prompt": "若 n=10，S²=4，σ²=2，计算 (n−1)S² / σ²，只填整数。",
  "answer": 18,
  "tolerance": 0,
  "hint": "自由度为 n−1。",
  "explanation": "(10−1)×4÷2=18。"
}
```

`answer`: finite number with absolute value ≤10¹². `tolerance`: absolute grading tolerance in [0,1], choose 0 for exact integers or an explicit appropriate precision for decimals (e.g. 0.0005 for an answer rounded to 3 decimal places). The UI accepts decimal numbers and scientific notation, not arbitrary symbolic expressions/fractions such as `1/2` or `sqrt(2)`; ask for a decimal when necessary. Feedback explains the answer and likely conceptual errors. For numeric inputs do not claim detection of a specific wrong reasoning path without evidence.

## Widgets

Each widget is `{"type": "name", "params": {...}}`. The renderer calculates the graph and values itself, independently of model-generated code. It does **not** support arbitrary graph equations, external images, chemistry, or JavaScript. Match the precise model and parameter bounds below; select `null` if unavailable.

| `type` | Mathematical model | Required parameters |
|---|---|---|
| `distribution_pdf` | Density: χ², t, F | Integer `family`: 0=χ², 1=t, 2=F. Integer `df1`, `df2`: 3–30; df2 ignored unless family=2. This draws a density curve, not a shaded tail probability or quantile table. |
| `ellipse` | x²/a²+y²/b²=1 (horizontal major axis) | `a` [1,30], `b` [0.25,30], b<a |
| `quadratic` | y=ax²+bx+c | `a` [−5,5], |a|≥0.1; `b` [−30,30], `c` [−50,50], `x` [−50,50], absolute vertex x-coordinate ≤100 |
| `parabola_tangent` | y=x²/(2p) | `p` [0.1,10], `x` [−40,40] |
| `circle_chord` | x²+y²=r², chord on y=k | `r` [0.5,30], `k` [−30,30], |k|≤r |
| `binomial` | B(n,p), P(X=k) | Integer `n` [1,12], `k` [0,12] with k≤n; `p` [0,1] |
| `log_symmetry` | Only ln(x/(2−x))+ax+b(x−1)³, 0<x<2 | `a` [−5,3], `b` [−3,3], `x` [0.02,1.98] |

Example complete lesson: [example-course.json](example-course.json).

## Delivery semantics

A primary wrong answer displays actual feedback and unlocks `retry`; a hint is recorded; skipping counts as needing review. Offline scores and progress remain local to the current page; restart/reload resets the session. All grading keys are included as validated data, not protected secrets. Mathematical answers are verified by the author/teacher, not by the shape validator. The HTML defaults to an AI-unverified label; `--teacher-reviewed` is explicit confirmation of independent teacher review, not a self-certifying flag for the generating model.
