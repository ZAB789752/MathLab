---
name: mathlab-micro-lesson
description: Create teacher-ready, self-contained offline interactive mathematics micro-lessons as a single HTML file from a topic, learning objective, or lesson material. Use for preparing lessons with step-by-step explanations, manipulable graphs, interactive choice or numeric practice, feedback and remedial exercises, and a student-side progress report. Not for grading high-stakes exams or live model chat.
---

# MathLab Micro-Lesson

Build a portable student lesson with the model/agent you are already using. Do not call another model API, request a key, or require the MathLab web server. The bundled Python builder and renderer produce one HTML file with offline fonts, mathematical notation, interactive graphs, quizzes, and progress report.

## Workflow

1. Establish topic, audience/level, and learning objectives from the request and supplied material. Ask only if those materially change the lesson. Use the user's language. For longer subjects, make a series of lessons rather than overloading one lesson.
2. Read [references/lesson-schema.md](references/lesson-schema.md). Author a UTF-8 `course.json` using the stated structure: 3–6 sequential micro-steps, each focused on one concept. Each step has a short explanation, one primary practice question, one *different* remedial question, optional matching mathematical widget, and tailored feedback. Do not show the primary answer before the student submits. Use `null` when the available widgets do not truly represent the content.
3. Independently check all definitions, conditions, conventions, correct options, numeric answers/tolerances, feedback, and widget mapping. In probability tasks state which tail the critical value denotes and distinguish equality from a table-based bound. Verify representative calculations with available mathematical tools when useful. Never make up a source or treat AI output as verified merely because it parsed successfully. Avoid personal/student data in the lesson.
4. From any working directory, run the bundled script using Python 3.10+:

   ```bash
   python <skill-folder>/scripts/build_lesson.py course.json lesson.html
   ```

   Use `--teacher-reviewed` **only** if the teacher explicitly confirms independent review. The default HTML marks generated content and answer keys as needing checking. The builder rejects malformed JSON, unsafe/unsupported widget data, invalid numeric answers, and overwriting an existing file; revise the input and run again, choosing a fresh output filename as needed. Do not replace the deterministic renderer with arbitrary generated HTML or JavaScript.
5. Open the output locally if you have a browser, preferably with network disabled. Confirm the first step opens immediately, formulas/controls display, incorrect answers provide feedback and a distinct retry, correct or skipped steps can advance, and the final report records actual attempts. If browser testing is unavailable, state that limitation; the builder and bundled logic tests still provide a validation path. For a known example, use `references/example-course.json` as input.
6. Deliver the single `.html` file to the teacher, with a short note that students download it and open it in a modern browser. Students do not need an API key, account, installed skill, or network. Their answers stay in the page for the current session; there is no remote collection or cross-device progress sync. The answer key is embedded intentionally for local feedback, so this is a formative practice resource, not a secure test. Deliver the source JSON only if requested (useful for teacher editing and rebuilding).

## Using this on another agent

- If the agent supports native Skills, install/copy the complete `mathlab-micro-lesson` folder using that host's documented mechanism. Invoke it with the requested topic and level. The Skill folder must retain `scripts/`, `references/`, and `assets/`.
- If it does not support native Skills but can read files and run Python, attach the complete folder or its ZIP (extract it first). Tell the agent: “Read SKILL.md and references/lesson-schema.md, generate a checked course.json for my topic, run scripts/build_lesson.py, and return the resulting single HTML.” This uses that agent’s own model credits, where applicable, not a separate MathLab account.
- If it is ordinary text-only chat, it can read the schema and generate the course JSON, but it cannot itself produce/run the interactive HTML artifact. Save its JSON in a UTF-8 file and run the same builder locally, or hand the JSON to an agent with file and Python execution capabilities.

Do not promise that every agent platform loads `SKILL.md` natively or runs Python. Merely providing the text of the Skill without the bundled renderer is insufficient to reproduce the standalone artifact.
