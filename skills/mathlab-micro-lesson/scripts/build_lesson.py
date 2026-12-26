#!/usr/bin/env python3
"""Package the MathLab v0.5 renderer + validated lesson data into one offline HTML file.

Uses Python's standard library only. There are deliberately no model API calls.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
from pathlib import Path
import sys

from course_schema import validate_course

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "assets" / "lesson-template.html.gz"
MARKER = "/* MATHLAB_SKILL_LESSON_DATA */"
MAX_INPUT_BYTES = 256 * 1024
# Same mathematics widget allowlist and bounds as MathLab v0.5's server.py.
WIDGETS = {
    "log_symmetry": {"a": (-5, 3), "b": (-3, 3), "x": (0.02, 1.98)},
    "ellipse": {"a": (1, 30), "b": (0.25, 30)},
    "quadratic": {"a": (-5, 5), "b": (-30, 30), "c": (-50, 50), "x": (-50, 50)},
    "parabola_tangent": {"p": (0.1, 10), "x": (-40, 40)},
    "circle_chord": {"r": (0.5, 30), "k": (-30, 30)},
    "binomial": {"n": (1, 12), "p": (0, 1), "k": (0, 12)},
}


def validate_widget(w, subject=None):
    if not isinstance(w, dict) or not isinstance(w.get("type"), str) or w["type"] not in WIDGETS or not isinstance(w.get("params"), dict):
        return None
    kind = w["type"]
    values = {}
    for key, (lo, hi) in WIDGETS[kind].items():
        v = w["params"].get(key)
        if type(v) not in (int, float) or not lo <= v <= hi or not math.isfinite(v):
            return None
        values[key] = v
    if kind == "ellipse" and values["b"] >= values["a"]:
        return None
    if kind == "quadratic" and (abs(values["a"]) < .1 or abs(values["b"] / (2 * values["a"])) > 100):
        return None
    if kind == "circle_chord" and abs(values["k"]) > values["r"]:
        return None
    if kind == "binomial":
        if any(values[k] != int(values[k]) for k in ("n", "k")) or values["k"] > values["n"]:
            return None
        for k in ("n", "k"):
            values[k] = int(values[k])
    return {"type": kind, "params": values}


def strict_dict(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"Duplicate JSON key: {k}")
        result[k] = v
    return result


def reject_constant(value):
    raise ValueError(f"Non-finite JSON value: {value}")


def load_course(path: Path):
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise ValueError(f"Lesson JSON exceeds {MAX_INPUT_BYTES} bytes")
    raw = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=strict_dict, parse_constant=reject_constant)
    clean = validate_course(raw, validate_widget)
    for i, (src, dst) in enumerate(zip(raw["steps"], clean["steps"]), 1):
        if src.get("widget") is not None and dst["widget"] is None:
            raise ValueError(f"Step {i}: invalid/unsupported widget. Correct its parameters or use null.")
    return clean


def build_html(course, *, reviewed=False):
    clean = dict(course)
    # Never trust a status field originating in model JSON. Only an explicit human-review flag changes the badge.
    if reviewed:
        clean["status"] = "verified"
    else:
        clean["status"] = "ai_unverified"
    # JSON is a literal data object, not generated executable code. Escape HTML script terminators
    # and Unicode line separators, even if an input title contains a literal </script>.
    payload = json.dumps({"lesson": clean}, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    data = "/* EXPORT_DATA */\nconst EXPORTED_PAPER=" + payload + ";\n/* END_EXPORT_DATA */"
    template = gzip.decompress(TEMPLATE.read_bytes()).decode("utf-8")
    if template.count(MARKER) != 1:
        raise ValueError("Invalid bundled template marker")
    return template.replace(MARKER, data, 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course", type=Path, help="Teacher-reviewed or AI-authored lesson JSON")
    parser.add_argument("output", type=Path, help="Single offline .html file (parent must exist)")
    parser.add_argument("--teacher-reviewed", action="store_true", help="Only set if a teacher explicitly confirmed independent checking of the content, quiz keys and graph mapping")
    args = parser.parse_args(argv)
    try:
        if args.output.suffix.lower() != ".html":
            raise ValueError("Output must be an .html file")
        if args.output.resolve() == args.course.resolve():
            raise ValueError("Refusing to overwrite input JSON")
        clean = load_course(args.course)
        html = build_html(clean, reviewed=args.teacher_reviewed)
        # Avoid accidental overwrite of an existing distributed lesson.
        with args.output.open("x", encoding="utf-8", newline="\n") as out:
            out.write(html)
        print(f"Created {args.output} ({len(clean['steps'])} steps, {len(html.encode('utf-8')):,} bytes; offline, no API)")
        return 0
    except (ValueError, OSError, TypeError, OverflowError, RecursionError) as exc:
        print(f"MathLab lesson build failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
