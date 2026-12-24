from pathlib import Path
import json, unicodedata
from docx import Document
import fitz
root=Path(__file__).parent
sample=json.loads((root/"chemistry.json").read_text())
doc=Document()
doc.add_heading(sample["title"],0)
for q in sample["questions"]:doc.add_paragraph(q["number"]+". "+q["prompt"])
doc.save(root/"化学示例试卷.docx")
(root/"化学示例试卷.txt").write_text("\n".join([sample["title"]]+[q["number"]+". "+q["prompt"] for q in sample["questions"]]),encoding="utf-8")
def ascii_math(s):
    return s.replace("℃","摄氏度").replace("→","->").replace("⇌","<=>").translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉","0123456789"))
pdf=fitz.open()
for i,q in enumerate(sample["questions"]):
    if i%4==0:
        page=pdf.new_page()
        if i==0:page.insert_text((60,65),"Chemistry: classroom examples (self-authored)",fontsize=15)
    j=i%4
    remain=page.insert_textbox(fitz.Rect(55,105+j*130,560,225+j*130),q["number"]+". "+ascii_math(q["prompt"]),fontsize=13,fontname="china-s")
    assert remain>=0,(q["number"],remain)
pdf.save(root/"化学示例试卷.pdf")
