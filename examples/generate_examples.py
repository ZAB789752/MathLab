from pathlib import Path
import json
from docx import Document
from docx.shared import Pt
import fitz
root=Path(__file__).parent
sample=json.loads((root/"sample.json").read_text())
doc=Document()
doc.add_heading(sample["title"],0)
for q in sample["questions"]:
    doc.add_paragraph(q["number"]+". "+q["prompt"])
doc.save(root/"数学示例试卷.docx")
(root/"数学示例试卷.txt").write_text("\n".join([sample["title"]]+[q["number"]+". "+q["prompt"] for q in sample["questions"]]),encoding="utf-8")
# Use built-in CJK font for read/write example; use common ASCII exponents for PDF text compatibility.
pdf=fitz.open()
page=pdf.new_page()
page.insert_text((60,65),"Sample Math Paper (Use DOCX for Chinese original)",fontsize=15)
for i,q in enumerate(sample["questions"]):
    page.insert_textbox(fitz.Rect(55,105+i*95,560,185+i*95),q["number"]+". "+q["prompt"].replace("²","^2").replace("−","-"),fontsize=13,fontname="china-s")
pdf.save(root/"数学示例试卷.pdf")
