#!/usr/bin/env python3
"""Audit the editable MISE review dossier against frozen research evidence.

This program does not import robot/model/research or publication-generator code.
Only new provenance.json and dossier-audit.json are written in this directory.
PDF page renders go to a temporary directory outside the repository. Prior
manuscripts, audits, results, checkpoints, and figure/table assets are read-only.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import unicodedata
from urllib.parse import unquote, urlsplit
import zipfile
import yaml

import pymupdf as fitz
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[2]
BASE = "e4a7a13647c6d987419fcd3c794bcbcaa633c91b"
DIR = "paper/review-pdf"
SELF = f"{DIR}/verify_dossier.py"
CONTENT = f"{DIR}/dossier-content.json"
LAYOUT = f"{DIR}/layout.json"
PPTX = f"{DIR}/mise-author-review-v1.pptx"
PDF = f"{DIR}/mise-author-review-v1.pdf"
INDEX = f"{DIR}/review-pdf-index.md"
PROVENANCE = f"{DIR}/provenance.json"
AUDIT = f"{DIR}/dossier-audit.json"
PRIOR_AUDIT = "paper/manuscript-audit-v0.4.json"
EVIDENCE = f"{DIR}/evidence-notes.json"
VISUAL_REVIEW = f"{DIR}/visual-review.json"
UNRELATED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
             "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
             "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}
TITLE = "MISE: A Simulation Study of Constrained Vision–Language Progress Gating for Bimanual Manipulation"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()


def load(path):
    def bad(x): raise ValueError("Non-finite JSON value: " + x)
    data = json.loads((ROOT/path).read_text(), parse_constant=bad)
    def finite(value):
        if isinstance(value,float) and not math.isfinite(value):raise ValueError("Non-finite float")
        if isinstance(value,dict):
            for child in value.values():finite(child)
        if isinstance(value,list):
            for child in value:finite(child)
    finite(data)
    return data


def normalize(text):
    text = unicodedata.normalize("NFKC",str(text))
    text = text.replace("−","-").replace("–","-").replace("—","-")
    text = text.replace("’","'").replace("‘","'").replace("“",'"').replace("”",'"')
    return "".join(text.split()).casefold()


def rgb_record(payload):
    with Image.open(io.BytesIO(payload)) as image:
        image.load()
        return {"dimensions_pixels":list(image.size),"rgb_sha256":sha(image.convert("RGB").tobytes())}


class Audit:
    def __init__(self):
        self.errors=[];self.warnings=[];self.tree={};self.identities={};self.sources={};self.hash_checks=[]
        for raw in git("ls-tree","-rz",BASE).split(b"\0"):
            if raw:
                meta,name=raw.split(b"\t",1);mode,kind,oid=meta.decode().split()
                self.tree[name.decode()]={"mode":mode,"kind":kind,"oid":oid}
        self.expected_new={SELF,CONTENT,LAYOUT,PPTX,PDF,INDEX,PROVENANCE,AUDIT,f"{DIR}/build_dossier.py",EVIDENCE,f"{DIR}/evidence-notes.md",VISUAL_REVIEW}

    def check(self,condition,message):
        if not condition:self.errors.append(message)
        return bool(condition)

    def identity(self,path):
        if path in self.identities:return self.identities[path]
        full=ROOT/path
        if not self.check(full.is_file(),"Missing file: "+path):return None
        b=full.read_bytes();record={"path":path,"sha256":sha(b),"bytes":len(b)}
        if path in self.tree:
            oid=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
            self.check(oid==self.tree[path]["oid"],"Frozen source changed: "+path)
        self.identities[path]=record
        return record

    def expect(self,record,origin):
        current=self.identity(record["path"])
        if current is None:return
        good=self.check(current["sha256"]==record["sha256"],f"Hash mismatch in {origin}: {record['path']}")
        if "bytes" in record:good=self.check(current["bytes"]==record["bytes"],f"Length mismatch in {origin}: {record['path']}") and good
        self.hash_checks.append({"origin":origin,"path":record["path"],"sha256":current["sha256"],"valid":good})

    def source(self,path,use,fields=None,units=None,transformation=None):
        identity=self.identity(path)
        if identity is None:return None
        self.check(path in self.tree,"Scientific source is not frozen: "+path)
        if path not in self.sources:self.sources[path]=dict(identity,uses=[])
        usage={"use":use,"fields":fields or ["entire frozen record"],"units":units or "source record/document",
               "transformation":transformation or "read-only reference; no scientific data modification"}
        if usage not in self.sources[path]["uses"]:self.sources[path]["uses"].append(usage)
        return identity

    def previous(self):
        previous=load(PRIOR_AUDIT)
        self.check(previous["status"]=="passed" and not previous["errors"],"Previous v0.4 audit did not pass")
        count=0;paths=set()
        for group in ["hash_checks","source_hash_trace","new_package_files_excluding_audit"]:
            for record in previous[group]:
                self.expect(record,"frozen v0.4 audit: "+group);count+=1;paths.add(record["path"])
        self.source(PRIOR_AUDIT,"Frozen v0.4 package integrity baseline")
        return {"audit":self.identity(PRIOR_AUDIT),"declared_hash_records_revalidated":count,
                "unique_declared_hash_paths":len(paths),"old_verifiers_or_generators_executed":False}

    def repository(self):
        changed=[];blobs=[];submodules=[]
        for path,entry in sorted(self.tree.items()):
            full=ROOT/path
            if entry["kind"]=="commit":
                current=subprocess.check_output(["git","-C",str(full),"rev-parse","HEAD"],cwd=ROOT).decode().strip()
                self.check(current==entry["oid"],"Submodule changed: "+path)
                dirty=subprocess.check_output(["git","-C",str(full),"status","--porcelain","--untracked-files=no"],cwd=ROOT).decode()
                self.check(not dirty,"Tracked submodule worktree changed: "+path)
                submodules.append({"path":path,"base_commit":entry["oid"],"current_commit":current,"tracked_worktree_clean":not dirty});continue
            try:
                data=os.readlink(full).encode() if entry["mode"]=="120000" else full.read_bytes()
                oid=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
                modes_ok=entry["mode"]=="120000" or bool(full.stat().st_mode&stat.S_IXUSR)==(entry["mode"]=="100755")
                if oid!=entry["oid"] or not modes_ok:changed.append({"path":path,"bytes_match":oid==entry["oid"],"mode_matches":modes_ok})
                blobs.append({"path":path,"git_blob":oid,"bytes":len(data)})
            except OSError as exc:changed.append({"path":path,"error":str(exc)})
        self.check(not changed,"Frozen tracked entries changed: "+str(changed))
        visible={x.decode() for x in git("ls-files","--others","--exclude-standard","-z").split(b"\0") if x}
        indexed={x.decode() for x in git("ls-files","-z").split(b"\0") if x}
        new=((visible|indexed)-set(self.tree))-UNRELATED
        self.check(new|{PROVENANCE,AUDIT}==self.expected_new,
                   f"New-file allowlist mismatch: missing={sorted(self.expected_new-new-{PROVENANCE,AUDIT})}; unexpected={sorted(new-self.expected_new)}")
        self.check(not (indexed&UNRELATED),"Unrelated personal files must remain untracked")
        return {"base_entries":len(self.tree),"base_blobs_checked":len(blobs),"all_prior_bytes_and_modes_unchanged":not changed,
                "changed_entries":changed,"submodules":submodules,
                "base_inventory_sha256":sha(json.dumps(blobs,sort_keys=True,separators=(",",":")).encode()),
                "new_path_allowlist":sorted(self.expected_new),"unrelated_untracked_present_not_opened":sorted(visible&UNRELATED),
                "portability":"The six unrelated personal paths may be absent in a fresh clone; present contents are never opened. Ignored temporary caches are outside the publication package."}

    def markdown(self):
        text=(ROOT/INDEX).read_text();records=[];external=0
        self.check(not re.search(r"\bTODO\b|\bTBD\b|\bFIXME\b|ASSEMBLY PENDING|SUMMARY PENDING",text),"Unfinished dossier-index marker")
        for token in MarkdownIt().parse(text):
            for child in token.children or []:
                destination=child.attrGet("href") if child.type=="link_open" else child.attrGet("src") if child.type=="image" else None
                if not destination:continue
                parsed=urlsplit(destination)
                if parsed.scheme or parsed.netloc:external+=1;continue
                target=((ROOT/INDEX).parent/unquote(parsed.path)).resolve() if parsed.path else ROOT/INDEX
                try:path=target.relative_to(ROOT).as_posix()
                except ValueError:self.errors.append("Index link leaves repository: "+destination);continue
                exists=target.exists() or path in {PROVENANCE,AUDIT}
                self.check(exists,"Broken dossier-index link: "+destination)
                records.append({"destination":destination,"target":path,"exists":exists})
        return {"local_links":records,"external_links_not_refetched":external}

    def render_pages(self,directory=None):
        destination=Path(directory) if directory else Path(tempfile.mkdtemp(prefix="mise-dossier-pages-"))
        if destination.resolve().is_relative_to(ROOT):raise ValueError("Page render directory must be outside the repository")
        destination.mkdir(parents=True,exist_ok=True)
        doc=fitz.open(ROOT/PDF);records=[]
        for i,page in enumerate(doc):
            pix=page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
            png=pix.tobytes("png");path=destination/f"page-{i+1:02d}.png";path.write_bytes(png)
            records.append({"page":i+1,"temporary_basename":path.name,"png_sha256":sha(png),"dimensions_pixels":[pix.width,pix.height],"dpi":108})
        doc.close()
        return destination,records

    def content_and_layout(self):
        content=load(CONTENT);layout=load(LAYOUT);evidence=load(EVIDENCE)
        self.check(content["base_sha"]==layout["base_sha"]==evidence["frozen_research_head"]==BASE,"Dossier frozen-base mismatch")
        self.check(content["title"]==TITLE,"Frozen title mismatch")
        self.check(layout["schema"]=="mise.review-dossier.layout.v1","Unexpected layout schema")
        self.expect(layout["content"],LAYOUT);self.expect(layout["generator"],LAYOUT)
        for path,digest in layout["outputs"].items():self.expect({"path":path,"sha256":digest},LAYOUT)
        self.check(set(layout["outputs"])=={PPTX,PDF},"Expected actual editable PPTX and exported PDF")
        self.check(layout["slide_size_inches"]==[16.0,9.0],"Expected landscape 16×9-inch review pages")
        self.check(30<=layout["page_count"]<=45,"Page count outside requested approximate 30–45 range")
        self.check(len(content["pages"])==len(layout["pages"])==layout["page_count"],"Content/layout page count mismatch")
        export=layout["pdf_export"]
        self.check(export["exported_from_actual_editable_pptx"] is True and export["reduce_image_resolution"] is False and export["image_compression"]=="lossless","PDF export must derive from actual editable deck with lossless images")
        for record in evidence["source_inventory"]:self.expect(record,EVIDENCE)
        for fact in evidence["facts"]:
            for record in fact["sources"]:
                self.expect(record,f"{EVIDENCE}:{fact['id']}")
                self.source(record["path"],"Dossier fact "+fact["id"],record.get("selectors"),record.get("units"),record.get("transformation"))
        reports=[];seen=set()
        for index,(input_page,page) in enumerate(zip(content["pages"],layout["pages"]),1):
            self.check(page["id"]==input_page["id"] and page["id"] not in seen and page["index"]==index,"Page identity/order mismatch")
            seen.add(page["id"])
            for key in ["module","title","type","model_seed","environment_seed","model_seeds","environment_seeds"]:
                self.check(page.get(key)==input_page.get(key),f"Page metadata mismatch: {page['id']} {key}")
            self.check(bool(page["source_refs"]),"Missing per-page source provenance: "+page["id"])
            for record in page["source_refs"]:
                self.expect(record,page["id"])
                self.source(record["path"],f"Page {index} {page['id']}",record.get("fields"),record.get("units"),record.get("transformation"))
            images=[];ids=set()
            for obj in page["objects"]:
                self.check(obj["shape_id"] not in ids,f"Duplicate shape ID on {page['id']}");ids.add(obj["shape_id"])
                x,y,w,h=obj["rect_inches"]
                self.check(x>=-.002 and y>=-.002 and w>=0 and h>=0 and x+w<=16.002 and y+h<=9.002,f"Offslide recorded object: {obj['id']}")
                if obj.get("text"):
                    self.check(obj["font_pt"]>=obj["minimum_font_pt"]-1e-6,"Text below declared font minimum: "+obj["id"])
                    self.check(obj["fit_diagnostic"]["estimated_height_inches"]<=obj["fit_diagnostic"]["available_height_inches"]+.001,"Recorded text-fit overflow: "+obj["id"])
                if obj["kind"]=="image":
                    self.expect(obj["source"],obj["id"])
                    self.source(obj["source"]["path"],f"Page {index} major visual {obj.get('major_visual_id',obj['id'])}",["complete original image"],"saved RGB pixels",obj["display_transform"])
                    pixel=rgb_record((ROOT/obj["source"]["path"]).read_bytes())
                    self.check(pixel["rgb_sha256"]==obj["source"]["rgb_sha256"] and pixel["dimensions_pixels"]==obj["source"]["dimensions_pixels"],"Source image pixel declaration mismatch: "+obj["id"])
                    iw,ih=pixel["dimensions_pixels"]
                    self.check(abs(w/h-iw/ih)<1e-6,"Scientific image aspect distortion: "+obj["id"])
                    effective=None
                    source_path=Path(obj["source"]["path"])
                    figure_prov=source_path.with_suffix(".provenance.json").as_posix()
                    if figure_prov in self.tree:
                        prov=load(figure_prov);self.source(figure_prov,f"Page {index} inherited figure provenance")
                        for record in prov.get("sources",[]):
                            self.expect(record,figure_prov)
                            self.source(record["path"],f"Page {index} underlying figure source",record.get("fields"),record.get("sample_units"),record.get("transformations"))
                        old_layout=prov.get("layout",{})
                        if "minimum_effective_font_pt" in old_layout:
                            effective=old_layout["minimum_effective_font_pt"]*(w*25.4/old_layout["intended_width_mm"])
                            self.check(effective>=8-1e-5,"Raster plot labels shrunk below 8pt: "+obj["id"])
                    if obj.get("minimum_width_mm"):
                        self.check(w*25.4>=obj["minimum_width_mm"]-1e-4,"Figure below approved insertion width: "+obj["id"])
                    images.append({"shape_id":obj["shape_id"],"major_visual_id":obj.get("major_visual_id",obj["id"]),
                                   "source":obj["source"],"figure_provenance":figure_prov if figure_prov in self.tree else None,
                                   "rect_inches":obj["rect_inches"],"effective_minimum_plot_font_pt":effective,
                                   "transformation":obj["display_transform"]})
            if input_page.get("edges"):
                declared={(edge["from"],edge["to"]) for edge in input_page["edges"]}
                drawn={(obj.get("from_node"),obj.get("to_node")) for obj in page["objects"] if obj["kind"]=="connector" and obj.get("from_node")}
                self.check(declared==drawn,"Native connector topology differs from content: "+page["id"])
            reports.append({"page":index,"id":page["id"],"module":page["module"],"type":page["type"],"title":page["title"],
                            "source_files":page["source_refs"],"result_artifacts":[r["path"] for r in page["source_refs"] if r["path"].startswith("artifacts/")],
                            "model_seed":page.get("model_seed"),"environment_seed":page.get("environment_seed"),
                            "model_seeds":page.get("model_seeds"),"environment_seeds":page.get("environment_seeds"),
                            "major_visuals":images,"native_object_count":sum(bool(o.get("native_editable")) for o in page["objects"]),
                            "transformation":"Publication-only arrangement of existing content; native editable text/diagrams and unchanged scientific media."})
        self.check(sum(p["type"]=="pair" for p in layout["pages"])==4,"Expected four enlarged real-frame pair pages")
        return content,layout,{"pages":reports,"evidence_notes":self.identity(EVIDENCE),"layout":self.identity(LAYOUT),
                               "pdf_export":export,"source_claim_scope":"Original frozen fields are referenced, not re-experimented or newly inferred."}

    def actual_presentation(self,layout):
        deck=Presentation(ROOT/PPTX);pdf=fitz.open(ROOT/PDF)
        self.check(len(deck.slides)==pdf.page_count==layout["page_count"],"PPTX/PDF/layout page counts differ")
        self.check(abs(deck.slide_width/914400-16)<1e-6 and abs(deck.slide_height/914400-9)<1e-6,"Actual editable-slide size differs")
        self.check(not deck.core_properties.author and not deck.core_properties.last_modified_by,"Do not invent author metadata in the editable source")
        pages=[];fonts={};pdf_image_cache={};all_visible=[]
        for index,(slide,page_spec,page) in enumerate(zip(deck.slides,layout["pages"],pdf),1):
            self.check(abs(page.rect.width-1152)<.1 and abs(page.rect.height-648)<.1,"Actual PDF page not 16×9-inch landscape")
            objects={o["shape_id"]:o for o in page_spec["objects"]}
            shapes={s.shape_id:s for s in slide.shapes}
            self.check(set(objects)==set(shapes),f"PPTX actual/recorded shape IDs differ on page {index}")
            text=page.get_text();normalized=normalize(text);all_visible.append(text)
            self.check("\ufffd" not in text and "\x00" not in text,f"Broken replacement glyph on PDF page {index}")
            self.check(len(text.strip())>35,f"PDF page {index} text missing/empty")
            self.check(normalize(f"{index} / {pdf.page_count}") in normalized,f"PDF page number missing/wrong on {index}")
            spans=[]
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines",[]):
                    for span in line["spans"]:
                        if not span["text"].strip():continue
                        rect=fitz.Rect(span["bbox"])
                        inside=rect.x0>=-.7 and rect.y0>=-.7 and rect.x1<=page.rect.width+.7 and rect.y1<=page.rect.height+.7
                        self.check(inside,f"PDF text span extends off page {index}: {span['text']!r}")
                        self.check(span["size"]>=8.5,f"Actual PDF native text below8.5pt on page {index}: {span['text']!r}")
                        spans.append({"text":span["text"],"font":span["font"],"font_size_pt":span["size"],"bbox_points":list(rect),"inside_page":inside})
            for font in page.get_fonts(full=True):
                xref=font[0]
                if xref not in fonts:
                    name,ext,kind,blob=pdf.extract_font(xref)
                    self.check(bool(blob),f"PDF font not embedded: {font[3]}")
                    fonts[xref]={"xref":xref,"name":name,"extension":ext,"type":kind,"embedded_bytes":len(blob),"sha256":sha(blob)}
            pdf_images=[]
            for info in page.get_image_info(hashes=True,xrefs=True):
                xref=info["xref"]
                if xref and xref not in pdf_image_cache:
                    extracted=pdf.extract_image(xref)
                    pdf_image_cache[xref]=rgb_record(extracted["image"])
                if xref:pdf_images.append({"xref":xref,**pdf_image_cache[xref],"bbox_points":list(info["bbox"])})
            image_checks=[];text_checks=[];native_nodes=[];connectors=[]
            for shape_id,obj in objects.items():
                shape=shapes[shape_id]
                actual=[shape.left/914400,shape.top/914400,shape.width/914400,shape.height/914400]
                self.check(all(abs(a-b)<3e-5 for a,b in zip(actual,obj["rect_inches"])),f"PPTX rectangle mismatch: {obj['id']}")
                if obj["kind"]=="image":
                    self.check(shape.shape_type==MSO_SHAPE_TYPE.PICTURE,"Scientific image is not picture: "+obj["id"])
                    self.check(all(abs(v)<1e-8 for v in [shape.crop_left,shape.crop_right,shape.crop_top,shape.crop_bottom,shape.rotation]),"PPTX image cropped/rotated: "+obj["id"])
                    pixel=rgb_record(shape.image.blob);source=obj["source"]
                    self.check(sha(shape.image.blob)==source["sha256"],"PPTX original image bytes changed: "+obj["id"])
                    self.check(pixel["rgb_sha256"]==source["rgb_sha256"] and pixel["dimensions_pixels"]==source["dimensions_pixels"],"PPTX image pixels changed: "+obj["id"])
                    matches=[r for r in pdf_images if r["rgb_sha256"]==source["rgb_sha256"] and r["dimensions_pixels"]==source["dimensions_pixels"]]
                    self.check(bool(matches),"No lossless matching scientific image in PDF: "+obj["id"])
                    matching_geometry=False
                    for match in matches:
                        rect=match["bbox_points"]
                        bounds=[rect[0]/72,rect[1]/72,(rect[2]-rect[0])/72,(rect[3]-rect[1])/72]
                        if all(abs(a-b)<.003 for a,b in zip(bounds,obj["rect_inches"])):matching_geometry=True
                    self.check(matching_geometry,"PDF image placement/aspect differs from editable source: "+obj["id"])
                    image_checks.append({"shape_id":shape_id,"source":source,"pptx_file_bytes_identical":sha(shape.image.blob)==source["sha256"],
                                         "pdf_lossless_pixel_match":bool(matches),"pdf_geometry_matches":matching_geometry,"pdf_image_xrefs":[m["xref"] for m in matches]})
                if obj.get("text"):
                    self.check(shape.has_text_frame and shape.text==obj["text"],"PPTX native text mismatch: "+obj["id"])
                    for p in shape.text_frame.paragraphs:
                        for run in p.runs:
                            if run.text:self.check(run.font.size is not None and abs(run.font.size.pt-obj["font_pt"])<1e-5,"PPTX font property mismatch: "+obj["id"])
                    x,y,w,h=obj["rect_inches"]
                    rectangle=fitz.Rect(x*72-1,y*72-1,(x+w)*72+1,(y+h)*72+1)
                    extracted=page.get_textbox(rectangle)
                    # Unicode whitespace can move between extraction lines; a
                    # normalized contiguous match detects missing/clipped tails.
                    complete=normalize(obj["text"]) in normalize(extracted)
                    self.check(complete,f"PDF textbox text incomplete/clipped page{index} {obj['id']}: {obj['text'][:100]!r}")
                    text_checks.append({"shape_id":shape_id,"kind":obj["kind"],"native_editable":obj.get("native_editable"),
                                        "source_text_sha256":sha(obj["text"].encode()),"complete_in_actual_pdf_box":complete})
                if obj["kind"]=="table":
                    self.check(shape.has_table,"PPTX table flattened/missing")
                    for cell in obj["cells"]:
                        actual_cell=shape.table.cell(cell["row"],cell["column"])
                        self.check(actual_cell.text==cell["text"],"Native table cell mismatch")
                        self.check(normalize(cell["text"]) in normalized,f"PDF table cell missing on page{index}: {cell['text']!r}")
                if obj["kind"]=="diagram-node":
                    self.check(shape.shape_type!=MSO_SHAPE_TYPE.PICTURE and obj.get("native_editable") is True,"Review schematic node flattened")
                    native_nodes.append({"node_id":obj["node_id"],"shape_id":shape_id,"role":obj.get("role")})
                if obj["kind"]=="connector" and obj.get("from_node"):
                    self.check(shape.shape_type==MSO_SHAPE_TYPE.LINE and obj.get("native_editable") is True,"Review schematic connector not native")
                    connectors.append({"from":obj["from_node"],"to":obj["to_node"],"segment":obj.get("segment_index"),"shape_id":shape_id})
            if page_spec["type"] in {"diagram","architecture","dag","model","recovery","flow"}:
                self.check(len(native_nodes)>=3 and len(connectors)>=2,f"Editable review schematic missing native topology on page {index}")
            self.check(len(pdf_images)==len(image_checks),f"Unexpected raster resource/flattened page image on page {index}")
            notes=slide.notes_slide.notes_text_frame.text
            for ref in page_spec["source_refs"]:
                self.check(ref["path"] in notes and ref["sha256"] in notes,"Missing internal PPTX page provenance: "+page_spec["id"])
            pages.append({"page":index,"id":page_spec["id"],"text_sha256":sha(text.encode()),"native_text_spans":spans,
                          "text_checks":text_checks,"scientific_images":image_checks,"native_diagram_nodes":native_nodes,
                          "native_diagram_connectors":connectors,"actual_object_count":len(shapes),"notes_have_source_hashes":True})
        pdf.close()
        return {"pages":pages,"page_count":len(pages),"embedded_fonts":list(fonts.values()),
                "all_scientific_image_occurrences":sum(len(p["scientific_images"]) for p in pages),
                "visible_text":"\n".join(all_visible),
                "checks_scope":"Actual PPTX XML objects/fonts/media, PDF extracted native text/geometry/fonts, and lossless per-page scientific image pixels; not a replacement for the separately recorded complete visual render pass."}

    def source_selectors(self,content):
        records=[]
        for page in content["pages"]:
            for ref in page["source_refs"]:
                path=ref["path"];suffix=Path(path).suffix
                if suffix not in {".json",".jsonl",".yaml",".yml"}:
                    records.append({"page":page["id"],"path":path,"fields":ref.get("fields",[]),
                                    "method":"Document section or code-symbol reference; independently reviewed semantically."});continue
                if suffix==".json":roots=[load(path)]
                elif suffix==".jsonl":roots=[json.loads(line) for line in (ROOT/path).read_text().splitlines() if line.strip()]
                else:roots=[yaml.safe_load((ROOT/path).read_text())]
                for selector in ref.get("fields",[]):
                    nodes=roots;ok=True
                    for part in selector.split("."):
                        match=re.fullmatch(r"([^\[\]]+)(?:\[([^\]]+)\])?",part)
                        if not match:ok=False;break
                        key,index=match.groups();next_nodes=[]
                        for node in nodes:
                            if not isinstance(node,dict) or key not in node:ok=False;continue
                            value=node[key]
                            if index is None:next_nodes.append(value)
                            elif index=="*":
                                if isinstance(value,dict):next_nodes.extend(value.values())
                                elif isinstance(value,list):next_nodes.extend(value)
                                else:ok=False
                            elif ":" in index:
                                parts=index.split(":")
                                if isinstance(value,list):next_nodes.extend(value[slice(*[int(p) if p else None for p in parts])])
                                else:ok=False
                            else:
                                try:next_nodes.append(value[int(index)] if isinstance(value,list) else value[index])
                                except (KeyError,IndexError,TypeError,ValueError):ok=False
                        nodes=next_nodes
                    ok=ok and bool(nodes)
                    self.check(ok,f"Nonexistent structured selector {page['id']} {path}:{selector}")
                    records.append({"page":page["id"],"path":path,"selector":selector,"matched_values":len(nodes),"valid":ok,
                                    "method":"Read-only key/index/wildcard traversal of original saved record; no recomputation."})
        return records

    def claim_guards(self,content,actual):
        pages={p["id"]:p for p in content["pages"]};guards=[]
        def guard(name,condition,description):
            self.check(condition,"Claim-boundary guard failed: "+name)
            guards.append({"name":name,"passed":bool(condition),"scope":description})
        def edges(page):return {(e["from"],e["to"]) for e in pages[page].get("edges",[])}
        guard("exact sparse task DAG",edges("p06")=={("n1","n3"),("n3","n4"),("n4","n5"),("n1","n6")},
              "Only four prerequisite edges; nodes 2 and 7 remain independent. Schedule is presented separately.")
        architecture=edges("p04")
        guard("classifier authority boundary",("vla","gate") in architecture and not any(a=="vla" and b in {"dag","motor","recover"} for a,b in architecture),
              "Classifier advises authorization; it does not generate the DAG, continuous actions, or recovery policies.")
        guard("independent physical evaluator is not controller feedback",edges("p05")=={("physical","place"),("physical","handoff"),("place","endpoint"),("handoff","endpoint"),("integrity","endpoint")},
              "Physical certification is independent scoring, not online recovery/gate feedback.")
        guard("classifier architecture paths",edges("p13")=={("rgb","res"),("txt","emb"),("res","fusion"),("emb","fusion"),("fusion","classes")},
              "Visual/text classifier diagram has no motor-output edge.")
        joined=normalize(json.dumps(content,ensure_ascii=False))
        guard("readiness AUC provenance gap disclosed","0.8446" in joined and "notreportedasaresult" in joined,
              "Requested AUC lacks a located frozen source; it is not promoted to an established result.")
        guard("author approvals not invented","approvalsarenotinferred" in joined and "author" in joined,
              "No invented author names, approvals, venue, or declaration statements.")
        for page_id,terms in {
            "p15":["deterministic","2","180"],"p20":["50","28","39","8","3"],
            "p21":["56","66","27","0.003489705660270892"],"p23":["68/93","73/93","0.1796875"],
            "p25":["1,665","five"],"p32":["47","50"],"p34":["2026","2","4","3","lagging"],
            "p35":["29/30","0/30","30","29"],"p37":["0/1","63000","not"],
            "p38":["50","300","not"],"p39":["fork","regrasp","dwell","contrast"]}.items():
            text=normalize(json.dumps(pages[page_id],ensure_ascii=False))
            guard("key denominator/qualification "+page_id,all(normalize(term) in text for term in terms),
                  "Presence guard only; exact scientific meanings were independently reviewed against frozen structured sources.")
        guard("no unfinished assembly markers",not re.search(r"\bTODO\b|\bTBD\b|\bFIXME\b|ASSEMBLY PENDING|SUMMARY PENDING",json.dumps(content)),
              "Intentional review-schematic labels and unresolved author decisions are not assembly placeholders.")
        # Re-read saved decision sequences only. This is neither inference nor
        # execution, and it distinguishes lagging estimates from a temporal fall.
        sequences=[]
        for seed in range(9101,9131):
            path=f"artifacts/research/vla_closed_loop_contrast_episodes/seed_{seed}_vla_strong.json"
            record=load(path);result=record["result"];decisions=result["decisions"]
            predicted=[d["predicted_phase"] for d in decisions]
            expected=[d["expected_phase"] for d in decisions]
            latest=[d["latest_completed_phase"] for d in decisions]
            good=predicted==[1,1,2,2] and expected==[1,2,3,4] and latest[-1]==3 and decisions[-1]["accepted"] is False
            self.check(good,"Unexpected saved strong-contrast sequence: "+path)
            identity=self.source(path,"Saved strong-contrast temporal sequence claim guard",["result.decisions[*].predicted_phase","result.decisions[*].expected_phase","result.decisions[*].latest_completed_phase","result.decisions[*].accepted"],"one episode at one environment seed; fixed model seed 2026","Read-only extraction, no new evaluation.")
            sequences.append({"environment_seed":seed,"model_seed":2026,"source":identity,"predicted":predicted,"expected":expected,"latest_completed":latest,"passed":good})
        guard("strong estimates lag without temporal regression",all(s["passed"] for s in sequences),
              "All 30 saved strong episodes predict 1,1,2,2; fourth prediction 2 lags latest completed 3 and eligible 4, but never falls from a prior predicted 3.")
        return {"guards":guards,"saved_strong_contrast_sequences":sequences,
                "limits":"Guard assertions supplement independent scientific review. They are not a new experiment or a general proof of every natural-language claim."}

    def study_scopes(self,pages):
        """Extract cohort identities from saved records, not from numeric prose."""
        raw="artifacts/research/"
        assignments={
            "p16":["recovery_comparison_100.json","recovery_candidate_ablation_100.json","robustness_severity_100.json"],
            "p17":["recovery_candidate_ablation_100.json"],
            "p18":["robustness_severity_100.json","fork_recovery_trace.json","handoff_trace.json"],
            "p19":["perception_visibility_ceiling_100.json"],
            "p20":["handoff_trace.json","handoff_proprioception_dev_2x.json","handoff_readiness_confirm_100.json"],
            "p21":["handoff_proprioception_dev_2x.json","handoff_readiness_confirm_100.json"],
            "p22":["handoff_gate_dev_20.json","handoff_stability_dwell_dev_20.json"],
            "p23":["handoff_dwell_confirm_100_analysis.json"],
            "p24":["vla_split_audit.json"],"p25":["vla_split_audit.json","vla_five_seed_reproducibility.json"],
            "p26":["vla_fresh_holdout_five_seed.json","vla_ood_five_seed.json"],
            "p27":["vla_fresh_holdout_five_seed.json","vla_ood_five_seed.json"],
            "p28":["vla_ood_five_seed.json"],"p29":["vla_ood_five_seed.json"],
            "p30":["vla_ood_five_seed.json"],"p31":["vla_ood_five_seed.json"],
            "p14":["vla_closed_loop_50_analysis.json"],"p32":["vla_closed_loop_50_analysis.json"],
            "p33":["vla_closed_loop_50_analysis.json"],"p35":["vla_closed_loop_contrast_analysis.json"],
            "p36":["vla_closed_loop_50_analysis.json"],
        }
        def extract(record):
            env=set();models=set();selectors=set()
            def walk(value,path=""):
                if isinstance(value,dict):
                    for key,child in value.items():
                        field=f"{path}.{key}" if path else key
                        target=None
                        if key in {"seed","environment_seed","seeds","represented_seed_ids","represented_trajectory_seeds"}:target=env
                        if key in {"training_seeds","model_seeds","model_training_seeds","model_seed","model_training_seed"}:target=models
                        if target is not None:
                            vals=child if isinstance(child,list) else [child]
                            vals=[v for v in vals if isinstance(v,int) and not isinstance(v,bool)]
                            if vals:target.update(vals);selectors.add(field)
                        # Per-model seed objects use generic `seed`; handle
                        # these at their parent rather than treating as scene IDs.
                        if key=="per_seed" and "model_seeds" in value:
                            for row in child:
                                if isinstance(row,dict) and isinstance(row.get("seed"),int):models.add(row["seed"])
                            continue
                        if key not in {"conditions","per_model_seed","per_seed"}:walk(child,field)
                elif isinstance(value,list):
                    for item in value:walk(item,path+"[*]")
            walk(record)
            return sorted(env),sorted(models),sorted(selectors)
        for page in pages:
            scope=[]
            for filename in assignments.get(page["id"],[]):
                path=raw+filename;record=load(path);env,models,fields=extract(record)
                identity=self.source(path,f"Page {page['page']} source-derived study seed metadata",fields,"literal environment/model seed IDs","Read-only set extraction and sorting; no outcome recomputation or new experiment.")
                scope.append({"source":identity,"fields":fields,"environment_seeds":env,"model_seeds":models,
                              "interpretation":"Each source retains its own cohort; overlapping seed IDs across studies do not imply globally fresh scenes or independent replications."})
            if page.get("environment_seed") is not None or page.get("model_seed") is not None:
                scope.append({"source":"page source_files and visual manifest references","environment_seeds":[page["environment_seed"]] if page.get("environment_seed") is not None else [],
                              "model_seeds":[page["model_seed"]] if page.get("model_seed") is not None else [],"interpretation":"Explicit selected single-episode/example identity; not a cohort summary."})
            page["study_scope"]=scope
            if not scope:page["study_scope_note"]="Conceptual, editorial, cross-study synthesis, or legacy deployment page; no single instantiated model/environment seed is implied. Source references retain individual study scope."
            if page["id"]=="p13":page["study_scope_note"]="Uninstantiated architecture schematic. Parameter-count support comes from all five frozen fits; this is not an inference from a selected checkpoint."
            if page["id"]=="p37":page["study_scope_note"]="The two ACT development smokes share environment seed 63000. A verified final-checkpoint-to-smoke identity and comparable model-training-seed cohort are not established; do not substitute a VLA training seed."
            if page["id"]=="p38":page["study_scope_note"]="Legacy prototype deployment/parity workload: 50 deterministic frame-command samples, not a matched environment-seed success study and not the corrected five-checkpoint VLA evaluation. No model/environment seed is invented for this page."

    def expand_inherited_sources(self):
        visited=set()
        while True:
            pending=[p for p in self.sources if p.endswith(".provenance.json") and p not in visited]
            if not pending:break
            for path in pending:
                visited.add(path);record=load(path)
                for child in record.get("sources",[]):
                    if not isinstance(child,dict) or "path" not in child:continue
                    if "sha256" in child:self.expect(child,path+":inherited source chain")
                    self.source(child["path"],"Inherited frozen visual provenance via "+path,child.get("fields",child.get("selectors")),
                                child.get("sample_units",child.get("units")),child.get("transformations",child.get("transformation")))

    def visual_review(self,renders):
        review=load(VISUAL_REVIEW);self.expect(review["pdf"],VISUAL_REVIEW)
        self.check(review.get("reviewer_kind")=="assistant visual inspection; not human approval","Visual review must not imply human approval")
        self.check(review.get("page_count")==len(renders),"Visual-review page count mismatch")
        reviewed={p["page"]:p for p in review["pages"]}
        self.check(set(reviewed)==set(range(1,len(renders)+1)),"Visual review must cover every actual PDF page")
        for render in renders:
            record=reviewed.get(render["page"],{})
            self.check(record.get("render_png_sha256")==render["png_sha256"],f"Visual review used another render: page {render['page']}")
            self.check(record.get("status")=="passed" and not record.get("unresolved_issues"),f"Unresolved visual issue on page {render['page']}")
        return {"record":self.identity(VISUAL_REVIEW),"reviewer_kind":review.get("reviewer_kind"),
                "all_pages_reviewed":len(reviewed),"pages":review.get("pages",[]),
                "approval_limit":"Assistant layout and readability inspection is not author, scientific, institutional, or journal approval."}

    def run(self):
        previous=self.previous()
        content,layout,page_provenance=self.content_and_layout()
        self.study_scopes(page_provenance["pages"])
        self.expand_inherited_sources()
        selectors=self.source_selectors(content)
        actual=self.actual_presentation(layout)
        claims=self.claim_guards(content,actual)
        render_directory,renders=self.render_pages()
        review=self.visual_review(renders)
        links=self.markdown();repository=self.repository()
        for page,render,observed in zip(page_provenance["pages"],renders,actual["pages"]):
            page["render"]=render;page["exported_page_text_sha256"]=observed["text_sha256"]
            page["presentation_file"]=self.identity(PPTX);page["pdf_file"]=self.identity(PDF)
        core=[self.identity(path) for path in sorted(self.expected_new-{PROVENANCE,AUDIT})]
        provenance={"schema":"mise.review-dossier.provenance.v1","frozen_research_head":BASE,
                    "title":TITLE,"generator":self.identity(SELF),"page_count":actual["page_count"],
                    "pages":page_provenance["pages"],"scientific_source_union":[self.sources[p] for p in sorted(self.sources)],
                    "source_selector_checks":selectors,"core_package_files_excluding_provenance_and_audit":core,
                    "no_new_scientific_data":True,"new_experiments":False,"new_model_inference":False,
                    "transformations":"Editable publication layout only. Existing scientific image bytes are embedded unchanged; PDF decoded RGB pixels are checked losslessly. No scientific retouching, replacement, or resampling.",
                    "omissions":"No temporary page renders or LibreOffice profiles are committed. Their per-page PNG hashes are retained. No author approval is inferred.",
                    "cycle_policy":"Provenance lists core files excluding itself and audit. Audit may hash provenance but never itself."}
        payload=json_bytes(provenance);(ROOT/PROVENANCE).write_bytes(payload)
        self.identities.pop(PROVENANCE,None)
        package=core+[self.identity(PROVENANCE)]
        actual.pop("visible_text",None)
        audit={"schema":"mise.review-dossier.audit.v1","status":"passed" if not self.errors else "failed",
               "frozen_research_head":BASE,"validator":self.identity(SELF),"errors":self.errors,"warnings":self.warnings,
               "previous_frozen_package":previous,"repository_integrity":repository,"page_count":actual["page_count"],
               "actual_editable_presentation_and_pdf":actual,"content_and_layout":page_provenance,
               "claim_boundary_checks":claims,"structured_source_selector_checks":selectors,"visual_review":review,
               "rendering":{"engine":"PyMuPDF","version":fitz.VersionBind,"all_pages_rendered":len(renders),"dpi":108,"pages":renders,"temporary_paths_excluded":True},
               "index_links":links,"hash_checks":self.hash_checks,"new_package_files_excluding_audit":package,
               "package_manifest_sha256":sha(json_bytes(package)),"source_count":len(self.sources),
               "prohibited_work_performed":{"experiments":False,"model_inference":False,"training":False,"simulator_execution":False,"old_generator_or_audit_execution":False,"frozen_file_edits":False},
               "limitations":["Assistant visual review is not author approval.","Readiness AUC approximately 0.8446 remains unverified and is explicitly excluded as an established result.","Manual final draw.io architecture/DAG figures remain author work; these review schematics are editable temporary interpretations.","This is an author-review dossier, not a journal-template conversion."]}
        (ROOT/AUDIT).write_bytes(json_bytes(audit))
        print(json.dumps({"status":audit["status"],"errors":self.errors,"base_blobs":repository["base_blobs_checked"],
                          "pages":actual["page_count"],"source_count":len(self.sources),"prior_hash_records":previous["declared_hash_records_revalidated"],
                          "audit_sha256":sha((ROOT/AUDIT).read_bytes()),"provenance_sha256":sha(payload),
                          "render_directory":str(render_directory)},indent=2))
        return 0 if not self.errors else 1


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--render-only",action="store_true",help="Render existing PDF pages to a temp directory; do not write dossier records")
    parser.add_argument("--render-directory",default=None,help="Existing/new external temporary directory; never a repository path")
    args=parser.parse_args();audit=Audit()
    if args.render_only:
        directory,pages=audit.render_pages(args.render_directory)
        print(json.dumps({"render_directory":str(directory),"pages":len(pages),"errors":audit.errors},indent=2))
        return 0 if not audit.errors else 1
    return audit.run()


if __name__=="__main__":
    raise SystemExit(main())
