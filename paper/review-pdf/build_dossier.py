#!/usr/bin/env python3
"""Build an editable MISE review deck and export that deck with LibreOffice.

This is a publication renderer, not a research runner. It imports no model,
robotics, or simulator modules, never invokes earlier publication generators,
and verifies every scientific image/source reference against the frozen tree.
Content and all claim decisions belong in dossier-content.json.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BASE = "e4a7a13647c6d987419fcd3c794bcbcaa633c91b"
SLIDE_W, SLIDE_H = 16.0, 9.0
FONT = "DejaVu Sans"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
COLORS = {
    "learned": ("E9F3FB", "1475AF"),
    "deterministic": ("F0F2F4", "5C6670"),
    "verification": ("EEF0FC", "505FA3"),
    "recovery": ("EAF5EF", "21845B"),
    "failure": ("FFF0E8", "C85D27"),
    "neutral": ("F7F8F9", "68727A"),
}
INK = "25313B"
MUTED = "65727E"
_FROZEN = {}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def frozen(path):
    if path not in _FROZEN:
        actual = (ROOT / path).read_bytes()
        old = subprocess.run(["git", "show", f"{BASE}:{path}"], cwd=ROOT,
                             capture_output=True, check=True).stdout
        if actual != old:
            raise ValueError(f"Frozen input changed: {path}")
        _FROZEN[path] = actual
    return _FROZEN[path]


def output_path(name):
    path = HERE / name
    if path.parent != HERE or path.suffix not in {".pptx", ".pdf", ".json"}:
        raise ValueError(f"Out-of-scope dossier output: {name}")
    rel = path.relative_to(ROOT).as_posix()
    if subprocess.run(["git", "cat-file", "-e", f"{BASE}:{rel}"], cwd=ROOT,
                      capture_output=True).returncode == 0:
        raise ValueError(f"Refusing to modify preexisting frozen file: {rel}")
    return path


def rgb(value):
    return RGBColor.from_string(value)


def approximate_lines(text, font_pt, width_pt, bold=False):
    """Pillow font metrics at 4 pixels/point, using the actual requested face."""
    font = ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR,
                              round(font_pt * 4))
    width = width_pt * 4
    result = []
    for paragraph in str(text).split("\n"):
        if not paragraph:
            result.append("")
            continue
        line = ""
        for word in paragraph.split():
            test = (line + " " + word).strip()
            if line and font.getlength(test) > width:
                result.append(line)
                line = word
            else:
                line = test
        result.append(line)
    return result


class Builder:
    def __init__(self, content, content_path):
        self.content = content
        self.content_path = content_path
        self.deck = Presentation()
        self.deck.slide_width = Inches(SLIDE_W)
        self.deck.slide_height = Inches(SLIDE_H)
        self.deck.core_properties.title = content["title"]
        self.deck.core_properties.subject = "Internal author-review dossier; simulation study"
        self.deck.core_properties.author = ""
        self.deck.core_properties.last_modified_by = ""
        self.deck.core_properties.keywords = "MISE; simulation; author review; editable source"
        self.pages = []
        self.current = None
        self.slide = None

    def record(self, shape, kind, rect, **extra):
        x, y, w, h = rect
        if x < -.002 or y < -.002 or w < 0 or h < 0 or x+w > SLIDE_W+.002 or y+h > SLIDE_H+.002:
            raise ValueError(f"Off-canvas object, page {self.current['id']}: {kind}, {rect}")
        row = {"id": f"{self.current['id']}:shape-{shape.shape_id}",
               "shape_id": shape.shape_id, "kind": kind,
               "rect_inches": [float(x), float(y), float(w), float(h)], **extra}
        self.current["objects"].append(row)
        return row

    def text(self, text, rect, size=18, minimum=None, bold=False, color=INK,
             align="left", kind="text", margins=.02, vertical="top",
             role=None, paragraph_spacing=4, line_spacing=1.12, **extra):
        if not str(text).strip():
            return None
        x,y,w,h = rect
        minimum = size if minimum is None else minimum
        chosen = float(size)
        lines = []
        while chosen >= minimum-.001:
            lines = approximate_lines(text, chosen, (w-2*margins)*72, bold)
            paragraphs = str(text).count("\n")+1
            # LibreOffice uses the font's full ascent/descent for baselines,
            # not the nominal point size. This 1.2 factor conservatively
            # covers the measured DejaVu Sans export metrics.
            needed = (chosen*1.2 + max(0,len(lines)-1)*chosen*line_spacing*1.2
                      + max(0,paragraphs-1)*paragraph_spacing)
            if needed <= (h-2*margins)*72 + .01:
                break
            chosen -= .5
        if chosen < minimum-.001:
            raise ValueError(f"Text does not fit page {self.current['id']} at {minimum} pt: {str(text)[:130]!r}; needs {needed/72:.2f} in, has {h:.2f} in")
        shape = self.slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        frame = shape.text_frame
        frame.clear()
        frame.auto_size = MSO_AUTO_SIZE.NONE
        frame.word_wrap = True
        frame.margin_left = frame.margin_right = Inches(margins)
        frame.margin_top = frame.margin_bottom = Inches(margins)
        frame.vertical_anchor = {"top":MSO_ANCHOR.TOP,"middle":MSO_ANCHOR.MIDDLE,"bottom":MSO_ANCHOR.BOTTOM}[vertical]
        for i,line in enumerate(str(text).split("\n")):
            p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            p.text = line
            p.alignment = {"left":PP_ALIGN.LEFT,"center":PP_ALIGN.CENTER,"right":PP_ALIGN.RIGHT}[align]
            p.space_before = Pt(0)
            p.space_after = Pt(paragraph_spacing if i < str(text).count("\n") else 0)
            p.line_spacing = line_spacing
            for run in p.runs:
                run.font.name = FONT
                run.font.size = Pt(chosen)
                run.font.bold = bold
                run.font.color.rgb = rgb(color)
        self.record(shape,kind,rect,text=str(text),font_name=FONT,font_pt=chosen,
                    requested_font_pt=size,minimum_font_pt=minimum,bold=bold,
                    role=role,native_editable=True,
                    fit_diagnostic={"method":"Actual DejaVu Sans glyph widths; conservative line-height estimate, then PDF review required",
                                    "estimated_lines":len(lines),"estimated_height_inches":needed/72,
                                    "available_height_inches":h-2*margins,"passed":True},**extra)
        return shape

    def box(self, rect, role="neutral", shape="box", fill=None, line=None,
            dashed=False, kind="shape", **extra):
        x,y,w,h = rect
        tag = MSO_SHAPE.DIAMOND if shape == "diamond" else MSO_SHAPE.ROUNDED_RECTANGLE if shape == "round" else MSO_SHAPE.RECTANGLE
        s = self.slide.shapes.add_shape(tag, Inches(x), Inches(y), Inches(w), Inches(h))
        s._element.spPr.append(OxmlElement("a:effectLst"))
        for effect in s._element.xpath("./p:style/a:effectRef"):
            effect.set("idx","0")
        bg,fg = COLORS[role]
        if fill == "none":
            s.fill.background()
        else:
            s.fill.solid();s.fill.fore_color.rgb=rgb(fill or bg)
        s.line.color.rgb = rgb(line or fg)
        s.line.width = Pt(.9)
        if dashed:s.line.dash_style=MSO_LINE_DASH_STYLE.DASH
        self.record(s,kind,rect,role=role,native_editable=True,shape_type=shape,**extra)
        return s

    def line(self, start, end, role="neutral", style="solid", arrow=True, **extra):
        s = self.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,
                Inches(start[0]),Inches(start[1]),Inches(end[0]),Inches(end[1]))
        s._element.spPr.append(OxmlElement("a:effectLst"))
        for effect in s._element.xpath("./p:style/a:effectRef"):
            effect.set("idx","0")
        s.line.color.rgb=rgb(COLORS[role][1]);s.line.width=Pt(1.25)
        if style != "solid":
            s.line.dash_style=MSO_LINE_DASH_STYLE.DASH if style=="dashed" else MSO_LINE_DASH_STYLE.ROUND_DOT
        if arrow:
            ln=s.line._get_or_add_ln();element=OxmlElement("a:tailEnd");element.set("type","triangle");element.set("w","sm");element.set("len","sm");ln.append(element)
        rect=(min(start[0],end[0]),min(start[1],end[1]),abs(end[0]-start[0]),abs(end[1]-start[1]))
        self.record(s,"connector",rect,start_inches=start,end_inches=end,role=role,
                    style=style,arrow_at_end=arrow,native_editable=True,**extra)
        return s

    def image(self,path,rect,minimum_width_mm=None,**extra):
        data=frozen(path)
        im=Image.open(io.BytesIO(data));array=im.convert("RGB")
        pw,ph=im.size;x,y,w,h=rect
        factor=min(w/pw,h/ph);dw,dh=pw*factor,ph*factor
        x+=(w-dw)/2;y+=(h-dh)/2
        if minimum_width_mm and dw*25.4 < minimum_width_mm-.08:
            raise ValueError(f"Figure shrunk below {minimum_width_mm} mm on {self.current['id']}: {path}; actual {dw*25.4:.2f}")
        picture=self.slide.shapes.add_picture(io.BytesIO(data),Inches(x),Inches(y),width=Inches(dw),height=Inches(dh))
        self.record(picture,"image",(x,y,dw,dh),source={"path":path,"sha256":sha(data),
                    "rgb_sha256":sha(array.tobytes()),"dimensions_pixels":[pw,ph]},
                    minimum_width_mm=minimum_width_mm,actual_width_mm=dw*25.4,
                    actual_height_mm=dh*25.4,aspect_ratio_error=abs(dw/dh-pw/ph),
                    display_transform="uniform aspect-preserving fit; no crop",
                    scientific_image_operations="none; original file bytes embedded unchanged",
                    native_editable=False,**extra)
        return (x,y,dw,dh)

    def paragraph_card(self,card,rect,font=18):
        x,y,w,h=rect;role=card.get("role","neutral")
        self.box(rect,role,kind="card-background")
        title_height=self.card_title_height(card,w)
        self.text(card.get("title",""),(x+.18,y+.14,w-.36,title_height),size=20,minimum=18,bold=True,color=COLORS[role][1],kind="card-title",role=role)
        parts=[]
        if card.get("body"):parts.append(card["body"])
        parts.extend("• "+str(b) for b in card.get("bullets",[]))
        if card.get("items"):parts.extend("□ "+str(b) for b in card["items"])
        self.text("\n".join(parts),(x+.18,y+.19+title_height,w-.36,h-title_height-.37),size=card.get("font_size",font),minimum=card.get("minimum_font",16),kind="card-body",role=role,paragraph_spacing=2 if card.get("bullets") else 0)

    def card_title_height(self,card,width):
        lines=len(approximate_lines(card.get("title",""),18,(width-.40)*72,True))
        return max(.46,(18*1.2+max(0,lines-1)*18*1.12*1.2)/72+.06)

    def card_minimum_height(self,card,width):
        parts=([card["body"]] if card.get("body") else [])+["• "+str(b) for b in card.get("bullets",[])]+["□ "+str(b) for b in card.get("items",[])]
        text="\n".join(parts);font=card.get("minimum_font",16)
        lines=len(approximate_lines(text,font,(width-.40)*72))
        needed=font*1.2+max(0,lines-1)*font*1.12*1.2
        if card.get("bullets"):needed+=text.count("\n")*2
        return self.card_title_height(card,width)+.37+needed/72+.055

    def header(self,page,index,total):
        self.text(str(page.get("module","MISE" )).upper(),(.6,.20,14.8,.25),size=11,bold=True,color=MUTED,kind="module-label")
        self.text(page["title"],(.6,.53,14.8,.55),size=27,minimum=24,bold=True,kind="page-title")
        if page.get("kicker"):
            if page["type"]=="figure":
                self.text(page["kicker"],(6.7,.20,8.7,.25),size=11,minimum=10,color=MUTED,align="right",kind="kicker")
            else:
                self.text(page["kicker"],(.6,1.08,14.8,.31),size=13,minimum=12,color=MUTED,kind="kicker")
        self.line((.6,8.55),(15.4,8.55),style="solid",arrow=False)
        self.text("MISE  |  AUTHOR REVIEW  |  SIMULATION STUDY",(.6,8.65,8.8,.19),size=9,color=MUTED,kind="footer")
        self.text(f"{index} / {total}",(14.2,8.63,1.2,.23),size=10,color=MUTED,align="right",kind="page-number")
        self.text(f"v0.4 manuscript · {BASE[:7]}",(10,8.65,3.8,.19),size=9,color=MUTED,align="right",kind="footer")

    def caption(self,page,y=7.93,h=.53):
        if page.get("caption"):
            self.text(page["caption"],(.63,y,14.74,h),size=12,minimum=11.5,color=MUTED,kind="caption",paragraph_spacing=0,line_spacing=1.08)

    def cover(self,page):
        self.text("SIMULATION STUDY · INTERNAL AUTHOR REVIEW",(.85,.68,14.1,.4),size=16,bold=True,color=COLORS["learned"][1],kind="cover-label")
        self.text(page.get("title",self.content["title"]),(.85,1.65,14.0,2.15),size=36,minimum=32,bold=True,kind="cover-title",line_spacing=1.16)
        self.text(page.get("subtitle",self.content.get("subtitle","Detailed Author-Review Research Dossier")),(.87,4.23,13.8,.65),size=25,minimum=23,color=MUTED,kind="cover-subtitle")
        self.line((.9,5.37),(15.1,5.37),role="learned",arrow=False)
        metadata=page.get("metadata",["Manuscript v0.4",f"Repository milestone {BASE[:7]}",f"Generated {self.content.get('generated_date','date not supplied')}"])
        self.text("\n".join(metadata),(.87,5.55,13.8,1.75),size=19,minimum=18,kind="cover-metadata",paragraph_spacing=8)
        self.text("For author review and paper improvement — not a journal submission PDF.",(.87,7.65,13.8,.4),size=16,color=MUTED,kind="cover-scope")
        self.text("1 / "+str(len(self.content["pages"])),(14.2,8.6,1.1,.23),size=10,align="right",color=MUTED,kind="page-number")

    def cards(self,page):
        cards=page.get("cards",[])
        if not cards and page.get("items"):
            cards=[{"title":"Review decisions","items":page["items"]}]
        columns=page.get("columns",2 if len(cards)>1 else 1)
        rows=math.ceil(len(cards)/columns)
        top=1.52
        if page.get("lead"):
            self.text(page["lead"],(.62,1.46,14.76,.74),size=19,minimum=17,kind="lead")
            top=2.28
        bottom=7.85 if page.get("caption") else 8.29
        gap=.25;w=(14.76-gap*(columns-1))/columns;h=(bottom-top-gap*(rows-1))/rows
        for i,card in enumerate(cards):
            r,c=divmod(i,columns);self.paragraph_card(card,(.62+c*(w+gap),top+r*(h+gap),w,h),font=18)
        self.caption(page,y=7.98,h=.52)

    def executive(self,page):
        """Special frozen-hypothesis layout; all substantive text stays editable."""
        cards=page["cards"];assert len(cards)==6
        if page.get("lead"):
            self.text(page["lead"],(.65,1.22,14.7,.60),size=16,minimum=15,kind="lead",paragraph_spacing=0)
        hypothesis=cards[0]
        self.box((.64,1.91,14.72,1.76),hypothesis.get("role","learned"),kind="hypothesis-card")
        self.text(hypothesis["title"],(.82,2.00,14.36,.34),size=19,minimum=18,bold=True,color=COLORS["learned"][1],kind="card-title")
        self.text(hypothesis["body"],(.82,2.39,14.36,1.22),size=17,minimum=16,kind="hypothesis-body",paragraph_spacing=0,line_spacing=1.08)
        for i,card in enumerate(cards[1:5]):
            row,col=divmod(i,2);x=.64+col*7.48;y=3.82+row*1.79
            self.box((x,y,7.24,1.65),card.get("role","neutral"),kind="contribution-card")
            self.text(card["title"],(x+.15,y+.09,6.94,.62),size=16,minimum=15.5,bold=True,color=COLORS[card.get("role","neutral")][1],kind="card-title",paragraph_spacing=0,line_spacing=1.05)
            self.text(card["body"],(x+.15,y+.75,6.94,.84),size=15.5,minimum=14.5,kind="card-body",paragraph_spacing=0,line_spacing=1.05)
        self.box((.64,7.53,14.72,.38),"failure",kind="nonclaims-strip")
        not_text="NOT: "+cards[5]["body"].replace("Not ","").replace(".\n"," · ").rstrip(".")
        self.text(not_text,(.78,7.56,14.44,.29),size=14,minimum=13,color=COLORS["failure"][1],kind="nonclaims",paragraph_spacing=0)
        self.caption(page,y=7.99,h=.51)

    def diagram(self,page):
        top=1.65 if page.get("lead") else 1.5
        if page.get("lead"):self.text(page["lead"],(.62,1.42,14.76,.42),size=17,minimum=15,kind="lead")
        area=(.65,top,14.7,6.05 if page.get("caption") or page.get("legend") else 6.7)
        nodes={n["id"]:n for n in page["nodes"]}
        positions={nid:(area[0]+n["x"]*area[2],area[1]+n["y"]*area[3],n["w"]*area[2],n["h"]*area[3]) for nid,n in nodes.items()}
        # Enclosing groups go behind the connectors and editable node shapes.
        for nid,n in nodes.items():
            if n.get("shape")=="group":
                rect=positions[nid];self.box(rect,n.get("role","neutral"),fill="none",dashed=True,kind="diagram-group",node_id=nid)
                self.text(n["label"],(rect[0]+.08,rect[1]+.035,rect[2]-.16,.33),size=n.get("font_size",14),minimum=12,bold=True,color=COLORS[n.get("role","neutral")][1],kind="diagram-group-label",node_id=nid)
        def port(nid,side):
            x,y,w,h=positions[nid]
            return {"left":(x,y+h/2),"right":(x+w,y+h/2),"top":(x+w/2,y),"bottom":(x+w/2,y+h)}[side]
        for edge in page.get("edges",[]):
            a,b=edge["from"],edge["to"]
            if "from_port" in edge:fp=edge["from_port"];tp=edge.get("to_port","left")
            else:
                dx=positions[b][0]-positions[a][0];dy=positions[b][1]-positions[a][1]
                fp,tp=("right","left") if abs(dx)>abs(dy) and dx>=0 else ("left","right") if abs(dx)>abs(dy) else ("bottom","top") if dy>=0 else ("top","bottom")
            coords=[port(a,fp)]+[(area[0]+p[0]*area[2],area[1]+p[1]*area[3]) for p in edge.get("via",[])]+[port(b,tp)]
            for j,(start,end) in enumerate(zip(coords[:-1],coords[1:])):
                self.line(start,end,edge.get("role","neutral"),edge.get("style","solid"),arrow=j==len(coords)-2,from_node=a,to_node=b,segment_index=j)
            if edge.get("label"):
                if "label_position" in edge:
                    lx=area[0]+edge["label_position"][0]*area[2];ly=area[1]+edge["label_position"][1]*area[3]
                else:lx=(coords[0][0]+coords[-1][0])/2-.85;ly=(coords[0][1]+coords[-1][1])/2-.22
                self.text(edge["label"],(lx,ly,edge.get("label_width",1.7),.44),size=edge.get("font_size",12),minimum=11,align="center",color=MUTED,kind="edge-label",from_node=a,to_node=b)
        for nid,n in nodes.items():
            if n.get("shape")=="group":continue
            rect=positions[nid];x,y,w,h=rect;role=n.get("role","neutral")
            self.box(rect,role,shape=n.get("shape","round"),kind="diagram-node",node_id=nid)
            text=n["label"]+("\n"+n["body"] if n.get("body") else "")
            padx=.18 if n.get("shape")!="diamond" else w*.23
            self.text(text,(x+padx,y+.04,w-2*padx,h-.08),size=n.get("font_size",16),minimum=n.get("minimum_font",14),bold=n.get("bold",False),align="center",vertical="middle",kind="diagram-node-label",role=role,node_id=nid,paragraph_spacing=0,line_spacing=1.04,margins=.01)
        if page.get("legend"):
            self.text(page["legend"],(.65,7.65,14.7,.29),size=12,minimum=11.5,color=MUTED,kind="diagram-legend")
        self.caption(page,y=8.00,h=.50)

    def figure(self,page):
        top=1.17
        # A 0.1 mm allowance accounts for integer-pixel dimensions of frozen
        # 180×170 mm PNG exports without ever shrinking their source 8 pt text.
        height=min(170.1/25.4,7.88-top)
        aside=page.get("aside",[])
        full=page.get("full_width",not aside)
        rect=(.63,top,14.74 if full else 9.2,height)
        self.image(page["image"],rect,page.get("minimum_width_mm",180),major_visual_id=page.get("visual_id",page["id"]))
        if aside:
            if full:raise ValueError("A full-width figure page cannot also contain aside cards")
            gap=.18;minimums=[self.card_minimum_height(c,5.3) for c in aside]
            extra=(height-gap*(len(aside)-1)-sum(minimums))/len(aside)
            if extra < -.01:raise ValueError(f"Aside too dense on {page['id']}: needs {sum(minimums)+gap*(len(aside)-1):.2f} in, available {height:.2f}")
            y=top
            for card,minimum in zip(aside,minimums):
                h=minimum+max(0,extra);self.paragraph_card(card,(10.06,y,5.3,h),font=18);y+=h+gap
        self.caption(page,y=7.99,h=.51)

    def pair(self,page):
        if len(page["images"])!=2:raise ValueError("Pair pages require exactly two saved images")
        image_size=5.72
        lefts=[1.10,9.18]
        top=1.92
        for i,item in enumerate(page["images"]):
            self.text(item["label"],(lefts[i]-.30,1.20,image_size+.6,.69),size=20,minimum=18,bold=True,align="center",kind="pair-label",line_spacing=1.04,paragraph_spacing=0)
            rect=self.image(item["path"],(lefts[i],top,image_size,image_size),major_visual_id=f"{page['id']}:frame-{i}")
            x,y,w,h=rect
            if item.get("caption"):
                self.text(item["caption"],(x-.2,y+h+.08,w+.4,.48),size=13,minimum=12,align="center",kind="pair-frame-caption")
            for j,c in enumerate(item.get("callouts",[])):
                anchor=(x+c["x"]*w,y+c["y"]*h)
                side=c.get("side","left" if j==0 else "right")
                if side in {"left","right"}:
                    labelx=x-.95 if side=="left" else x+w+.05
                    labely=y+(.20+j*.75)
                    target=(labelx+.82 if side=="left" else labelx,labely+.15)
                    box=(labelx,labely,.82,.42)
                else:
                    labelx=x+.2+j*2.0;labely=y+h+.65
                    target=(labelx+.75,labely);box=(labelx,labely,1.5,.4)
                self.line(target,anchor,role="neutral",arrow=False,scientific_callout=True)
                self.text(c["label"],box,size=12,minimum=11,align="center",kind="frame-callout",scientific_callout=True)
        if page.get("transition"):
            self.line((7.22,4.32),(8.72,4.32),role="deterministic")
            self.text(page["transition"],(7.01,4.57,1.92,1.10),size=14,minimum=12,align="center",kind="pair-transition")
        if page.get("explanation"):
            self.text(page["explanation"],(.65,7.75,14.7,.48),size=14,minimum=12,color=MUTED,kind="pair-explanation")
        if page.get("caption"):self.caption(page,y=8.27,h=.25)

    def table(self,page):
        headers=page["headers"];rows=page["rows"];ncols=len(headers)
        if any(len(r)!=ncols for r in rows):raise ValueError(f"Ragged table {page['id']}")
        x,y,w,h=.64,1.55,14.72,6.2 if page.get("caption") or page.get("note") else 6.68
        table_shape=self.slide.shapes.add_table(len(rows)+1,ncols,Inches(x),Inches(y),Inches(w),Inches(h))
        table=table_shape.table
        fractions=page.get("column_widths",[1/ncols]*ncols)
        assert len(fractions)==ncols and abs(sum(fractions)-1)<1e-6
        for col,f in zip(table.columns,fractions):col.width=Inches(w*f)
        all_rows=[headers]+rows;cell_records=[]
        for ri,row in enumerate(all_rows):
            for ci,value in enumerate(row):
                cell=table.cell(ri,ci);cell.text=str(value)
                cell.text_frame.word_wrap=True
                cell.text_frame.auto_size=MSO_AUTO_SIZE.NONE
                cell.margin_left=cell.margin_right=Inches(.12)
                cell.margin_top=cell.margin_bottom=Inches(.09)
                cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                cell.fill.solid();cell.fill.fore_color.rgb=rgb("E8EDF2" if ri==0 else "F6F8FA" if ri%2 else "FFFFFF")
                size=page.get("font_size",16);minimum=page.get("minimum_font",14)
                while size>=minimum:
                    count=len(approximate_lines(value,size,w*fractions[ci]*72-.24*72,ri==0))
                    need=size*1.2+max(0,count-1)*size*1.12*1.2
                    if need<=(h/(len(rows)+1)-.18)*72:break
                    size-=.5
                if size<minimum:raise ValueError(f"Table cell too dense: {page['id']} row{ri} col{ci}: {value}")
                for p in cell.text_frame.paragraphs:
                    p.space_after=Pt(0);p.line_spacing=1.12
                    for run in p.runs:
                        run.font.name=FONT;run.font.size=Pt(size);run.font.bold=ri==0;run.font.color.rgb=rgb(INK)
                cell_records.append({"row":ri,"column":ci,"text":str(value),"font_pt":size,"bold":ri==0,"estimated_lines":count})
        self.record(table_shape,"table",(x,y,w,h),native_editable=True,cells=cell_records,
                    column_width_fractions=fractions,rows=len(all_rows),columns=ncols)
        if page.get("note"):self.text(page["note"],(.65,7.83,14.7,.67),size=12,minimum=11.5,color=MUTED,kind="table-note",paragraph_spacing=0,line_spacing=1.08)
        else:self.caption(page,y=7.83,h=.67)

    def build(self):
        aliases={"map":"cards","checklist":"cards",
                 "flow":"diagram","architecture":"diagram","dag":"diagram",
                 "model":"diagram","recovery":"diagram"}
        ids=[p["id"] for p in self.content["pages"]]
        if len(set(ids))!=len(ids):raise ValueError("Page IDs must be unique")
        for index,page in enumerate(self.content["pages"],1):
            self.slide=self.deck.slides.add_slide(self.deck.slide_layouts[6])
            self.slide.background.fill.solid();self.slide.background.fill.fore_color.rgb=rgb("FFFFFF")
            refs=[]
            for item in page.get("source_refs",[]):
                refs.append({**item,"sha256":sha(frozen(item["path"]))})
            self.current={"id":page["id"],"index":index,"module":page.get("module"),
                "title":page["title"],"type":page["type"],"source_refs":refs,
                "model_seed":page.get("model_seed"),"environment_seed":page.get("environment_seed"),
                "model_seeds":page.get("model_seeds"),"environment_seeds":page.get("environment_seeds"),
                "objects":[],"caption":page.get("caption"),"new_experiments":False}
            self.pages.append(self.current)
            if page["type"]!="cover":self.header(page,index,len(self.content["pages"]))
            kind=aliases.get(page["type"],page["type"])
            if kind not in {"cover","cards","executive","diagram","figure","pair","table"}:
                raise ValueError(f"Unknown page type: {kind}")
            getattr(self,kind)(page)
            notes=["AUTHOR-REVIEW DOSSIER; NOT A JOURNAL SUBMISSION FIGURE.",f"Frozen research base: {BASE}",
                   f"Page ID: {page['id']}",f"Module: {page.get('module','')}"]
            if page.get("notes"):notes.append(page["notes"] if isinstance(page["notes"],str) else "\n".join(page["notes"]))
            notes.extend(f"SOURCE {r['path']} SHA256 {r['sha256']} FIELDS {json.dumps(r.get('fields',[]))}" for r in refs)
            for obj in self.current["objects"]:
                if obj["kind"]=="image":notes.append("VISUAL "+json.dumps(obj["source"],sort_keys=True))
            self.slide.notes_slide.notes_text_frame.text="\n".join(notes)
            print(f"{index:02d} {page['id']}: {page['type']} / {len(self.current['objects'])} editable/native media objects",flush=True)
        return self.deck


def export_pdf(pptx_path,pdf_path):
    executable=shutil.which("libreoffice") or shutil.which("soffice")
    if not executable:raise RuntimeError("LibreOffice is unavailable; editable PPTX exists, PDF export not attempted")
    options={"UseLosslessCompression":{"type":"boolean","value":"true"},
             "ReduceImageResolution":{"type":"boolean","value":"false"},
             "EmbedStandardFonts":{"type":"boolean","value":"true"},
             "ExportNotesPages":{"type":"boolean","value":"false"},
             "ExportHiddenSlides":{"type":"boolean","value":"false"}}
    with tempfile.TemporaryDirectory(prefix="mise-dossier-lo-") as temp:
        directory=Path(temp);profile=directory/"profile";dest=directory/"export";dest.mkdir()
        command=[executable,"-env:UserInstallation="+profile.as_uri(),"--headless","--convert-to",
                 "pdf:impress_pdf_Export:"+json.dumps(options,separators=(",",":")),"--outdir",str(dest),str(pptx_path)]
        result=subprocess.run(command,capture_output=True,text=True,timeout=180,check=True)
        exported=dest/(pptx_path.stem+".pdf")
        if not exported.exists():raise RuntimeError(f"LibreOffice did not produce a PDF: {result.stdout} {result.stderr}")
        shutil.copyfile(exported,pdf_path)
    return {"renderer":"LibreOffice Impress","version":subprocess.run([executable,"--version"],capture_output=True,text=True,check=True).stdout.strip(),
            "exported_from_actual_editable_pptx":True,"image_compression":"lossless","reduce_image_resolution":False,
            "temporary_isolated_user_profile":True}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--content",default="dossier-content.json")
    parser.add_argument("--stem",default="mise-author-review-v1")
    parser.add_argument("--export-pdf",action="store_true")
    args=parser.parse_args()
    content_path=HERE/args.content
    if content_path.parent!=HERE:raise ValueError("Content must be a dossier-local source file")
    content=json.loads(content_path.read_text())
    if content.get("base_sha",BASE)!=BASE:raise ValueError("Wrong declared frozen research base")
    builder=Builder(content,content_path);deck=builder.build()
    pptx_path=output_path(args.stem+".pptx");deck.save(pptx_path)
    outputs={pptx_path.relative_to(ROOT).as_posix():sha(pptx_path.read_bytes())}
    export=None
    if args.export_pdf:
        pdf_path=output_path(args.stem+".pdf");export=export_pdf(pptx_path,pdf_path)
        outputs[pdf_path.relative_to(ROOT).as_posix()]=sha(pdf_path.read_bytes())
    report={"schema":"mise.review-dossier.layout.v1","base_sha":BASE,
        "content":{"path":content_path.relative_to(ROOT).as_posix(),"sha256":sha(content_path.read_bytes())},
        "generator":{"path":Path(__file__).relative_to(ROOT).as_posix(),"sha256":sha(Path(__file__).read_bytes())},
        "slide_size_inches":[SLIDE_W,SLIDE_H],"page_count":len(builder.pages),
        "pages":builder.pages,"outputs":outputs,"pdf_export":export,
        "validation":{"all_referenced_frozen_sources_match":True,"scientific_images_embedded_without_editing":True,
                      "all_recorded_shapes_inside_slide":True,"textbox_fontfit_estimates_passed":True},
        "limits":["Text fitting is estimated from installed font glyph widths; actual exported PDF still requires independent visual/geometry review.",
                  "Native editable shapes are temporary review schematics, not author-approved final draw.io figures.",
                  "Original scientific image arrays are unchanged; external native labels and connector callouts remain editable."]}
    layout=output_path("layout.json");layout.write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
    print(json.dumps({"page_count":len(builder.pages),"outputs":outputs,"layout":layout.relative_to(ROOT).as_posix()},indent=2))


if __name__=="__main__":
    main()
