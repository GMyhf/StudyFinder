"""Build the Chinese PDF report. Requires ReportLab and Windows DengXian fonts."""
from __future__ import annotations
import html
import os
import re
import shutil
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Image, KeepTogether, LongTable, Paragraph, Preformatted, SimpleDocTemplate, Spacer, TableStyle, PageBreak

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"docs/submission-report.md"
OUTPUT=ROOT/"output/pdf/StudyFinder-report-draft.pdf"
GREEN=colors.HexColor("#356653")
INK=colors.HexColor("#26352f")
GREY=colors.HexColor("#6d746e")
WIDTH=A4[0]-96
TICK=chr(96)
FENCE=TICK*3

def fonts():
    directory=Path(os.environ.get("WINDIR",r"C:\Windows"))/"Fonts"
    pdfmetrics.registerFont(TTFont("ReportBody",str(directory/"Deng.ttf")))
    pdfmetrics.registerFont(TTFont("ReportBody-Bold",str(directory/"Dengb.ttf")))
    pdfmetrics.registerFontFamily("ReportBody",normal="ReportBody",bold="ReportBody-Bold",italic="ReportBody",boldItalic="ReportBody-Bold")

def inline(text):
    value=html.escape(text,quote=False)
    value=re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",value)
    value=re.sub(TICK+"([^"+TICK+"]+)"+TICK,r'<font color="#356653">\1</font>',value)
    value=re.sub(r"https://[A-Za-z0-9./_?=&;%:@+\-#]+",
                 lambda m:'<link href="'+html.escape(m.group(),quote=True)+'" color="#356653">'+m.group()+"</link>",value)
    return value

class PageNumbers(canvas.Canvas):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.states=[]
    def showPage(self):
        self.states.append(dict(self.__dict__))
        self._startPage()
    def save(self):
        count=len(self.states)
        for state in self.states:
            self.__dict__.update(state)
            self.setStrokeColor(colors.HexColor("#dde3dd"))
            self.setLineWidth(.5)
            self.line(48,A4[1]-34,A4[0]-48,A4[1]-34)
            self.setFillColor(GREY)
            self.setFont("ReportBody",8)
            self.drawString(48,A4[1]-26,"StudyFinder / 课程大作业报告")
            self.drawString(48,25,"软件版本 ae860aa  |  2026-12-30")
            self.drawRightString(A4[0]-48,25,f"{self._pageNumber} / {count}")
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

def build():
    fonts()
    body=ParagraphStyle("body",fontName="ReportBody",fontSize=10.3,leading=17.4,textColor=INK,wordWrap="CJK",spaceAfter=7)
    styles={
        "body":body,
        "h1":ParagraphStyle("h1",parent=body,fontName="ReportBody-Bold",fontSize=22,leading=31,spaceBefore=5,spaceAfter=12,textColor=GREEN,keepWithNext=True),
        "h2":ParagraphStyle("h2",parent=body,fontName="ReportBody-Bold",fontSize=14.5,leading=22,spaceBefore=16,spaceAfter=9,keepWithNext=True),
        "h3":ParagraphStyle("h3",parent=body,fontName="ReportBody-Bold",fontSize=11.5,leading=19,spaceBefore=10,spaceAfter=6,keepWithNext=True),
        "cell":ParagraphStyle("cell",parent=body,fontSize=9,leading=14,spaceAfter=0),
        "caption":ParagraphStyle("caption",parent=body,fontSize=8.6,leading=13,textColor=GREY,alignment=TA_CENTER,spaceAfter=10),
        "note":ParagraphStyle("note",parent=body,fontSize=9.1,leading=15,backColor=colors.HexColor("#f1f4ef"),borderPadding=8,leftIndent=8,rightIndent=8,spaceBefore=5,spaceAfter=12),
        "bullet":ParagraphStyle("bullet",parent=body,leftIndent=12,firstLineIndent=-8),
        "code":ParagraphStyle("code",parent=body,fontSize=8.3,leading=12,backColor=colors.HexColor("#f4f5f1"),borderPadding=8,spaceBefore=5,spaceAfter=12)}
    lines=SOURCE.read_text(encoding="utf-8").splitlines()
    story=[]
    figures=0
    i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:
            i+=1
            continue
        if line.startswith(FENCE):
            block=[]
            i+=1
            while i<len(lines) and not lines[i].strip().startswith(FENCE):
                block.append(lines[i])
                i+=1
            story.append(Preformatted("\n".join(block),styles["code"]))
            i+=1
            continue
        if line.startswith("|"):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith("|"):
                cells=[c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?",c) for c in cells):
                    rows.append(cells)
                i+=1
            n=len(rows[0])
            widths=[WIDTH*.25,WIDTH*.75] if n==2 else ([WIDTH*.22,WIDTH*.35,WIDTH*.43] if n==3 else [WIDTH/n]*n)
            data=[[Paragraph(inline(c),styles["cell"]) for c in row] for row in rows]
            table=LongTable(data,colWidths=widths,repeatRows=1,hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8eee5")),
                ("VALIGN",(0,0),(-1,-1),"TOP"),
                ("LINEBELOW",(0,0),(-1,0),.6,colors.HexColor("#a8b9a8")),
                ("LINEBELOW",(0,1),(-1,-1),.35,colors.HexColor("#dfe5dc")),
                ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),
                ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
                ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f8f9f5")])]))
            story.extend([table,Spacer(1,10)])
            continue
        match=re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)",line)
        if match:
            path=(SOURCE.parent/match[2]).resolve()
            if not path.is_file():
                raise FileNotFoundError(path)
            image=Image(str(path))
            factor=min((WIDTH-12)/image.imageWidth,405/image.imageHeight)
            image.drawWidth,image.drawHeight=image.imageWidth*factor,image.imageHeight*factor
            image.hAlign="CENTER"
            caption_text=match[1]
            following=i+1
            while following<len(lines) and not lines[following].strip():
                following+=1
            if following<len(lines) and re.match(r"^图[0-9]+：",lines[following].strip()):
                caption_text=lines[following].strip()
                i=following
            story.append(KeepTogether([Spacer(1,6),image,Spacer(1,6),Paragraph(inline(caption_text),styles["caption"])]))
            figures+=1
            i+=1
            continue
        heading=re.match(r"^(#{1,3})\s+(.+)$",line)
        if heading:
            if heading[2].startswith("四、") or re.match(r"^4\.[2-7]\s",heading[2]):
                story.append(PageBreak())
            story.append(Paragraph(inline(heading[2]),styles[f"h{len(heading[1])}"]))
            i+=1
            continue
        if line.startswith(">"):
            story.append(Paragraph(inline(line[1:].strip()),styles["note"]))
            i+=1
            continue
        if re.match(r"^[0-9]+\.\s",line):
            story.append(Paragraph(inline(line),styles["body"]))
            i+=1
            continue
        if line.startswith("- "):
            story.append(Paragraph("• "+inline(line[2:]),styles["bullet"]))
            i+=1
            continue
        paragraph=[line]
        i+=1
        while i<len(lines) and lines[i].strip() and not (lines[i].strip().startswith(FENCE) or re.match(r"^(#|>|- |\||!\[|[0-9]+\.\s)",lines[i].strip())):
            paragraph.append(lines[i].strip())
            i+=1
        story.append(Paragraph(inline(" ".join(paragraph)),styles["body"]))
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    document=SimpleDocTemplate(str(OUTPUT),pagesize=A4,leftMargin=48,rightMargin=48,topMargin=48,bottomMargin=44,
                              title="StudyFinder 课程大作业报告（草稿）",author="StudyFinder 项目",pageCompression=1)
    document.build(story,canvasmaker=PageNumbers)
    shutil.copy2(OUTPUT,ROOT/"docs/StudyFinder-report-draft.pdf")
    print("Created:",OUTPUT)
    print("Embedded real application screenshots:",figures)

if __name__=="__main__":
    build()
