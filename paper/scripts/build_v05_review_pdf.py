#!/usr/bin/env python3
"""Deterministic Markdown-to-PDF author-review formatter (not an experiment).

Reads only v0.5 prose/assets. Figure PDFs are embedded as vector pages when
available. Tables receive dedicated portrait/landscape pages, not screenshots.
All text is retained. This renderer imports no robotics, simulator or model code.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
from pathlib import Path
import re
import unicodedata

from markdown_it import MarkdownIt
import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
DEST = PAPER / "review-pdf"
QA = PAPER / "revision_v05/pdf_rendered_pages"
MD = MarkdownIt("commonmark", {"html": True}).enable("table")
PORTRAIT = fitz.Rect(0, 0, 595.276, 841.890)
LANDSCAPE = fitz.Rect(0, 0, 841.890, 595.276)
MARGIN = 32
CSS = """body { font-family: serif; font-size: 10.6pt; line-height: 1.24; color: #212529; }
p { margin-top: 0; margin-bottom: 8pt; text-align: justify; }
h1 { font-family: sans-serif; font-size: 19pt; line-height: 1.12; margin: 0 0 16pt; }
h2 { font-family: sans-serif; font-size: 14pt; line-height: 1.15; margin: 14pt 0 8pt; }
h3 { font-family: sans-serif; font-size: 11.6pt; margin: 11pt 0 6pt; }
h4 { font-family: sans-serif; font-size: 10.6pt; margin: 9pt 0 5pt; }
ul, ol { margin-top: 3pt; margin-bottom: 8pt; padding-left: 19pt; }
li { margin-bottom: 5pt; }
a { color: #2b3fa8; text-decoration: none; }
code { font-family: monospace; font-size: 8.4pt; }
pre { white-space: pre-wrap; font-size: 8.3pt; background: #f4f6f8; padding: 7pt; }
blockquote { margin-left: 12pt; border-left: 2pt solid #adb5bd; padding-left: 8pt; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; line-height: 1.16; }
th { background: #e6f4ef; font-family: sans-serif; font-weight: bold; }
th,td { padding: 5pt 4pt; border-bottom: 0.5pt solid #adb5bd; vertical-align: top; }
td p { margin: 0; text-align: left; }
.caption { font-family: sans-serif; font-size: 9pt; line-height: 1.13; text-align: left; }
"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path):
    return path.relative_to(ROOT).as_posix()


def safe_html(source):
    """Retain labels but suppress unresolved internal-PDF links across chunks."""
    source = re.sub(r'href="(?:#[^"]*|[^":]*\.md(?:#[^"]*)?)"', 'class="source-reference"', source)
    # Long hashes/paths must wrap instead of exceeding table or paragraph width.
    def break_long(match):
        value = match.group(0)
        return "&#8203;".join(value[i:i+20] for i in range(0, len(value), 20))
    source = re.sub(r"(?<=>)[^<>]+(?=<)", lambda m: re.sub(r"[A-Za-z0-9_./-]{45,}", break_long, m.group(0)), source)
    return source


def tokens_to_blocks(tokens):
    blocks, buffer = [], []
    i = 0
    def flush():
        if buffer:
            blocks.append({"kind": "text", "tokens": list(buffer)})
            buffer.clear()
    while i < len(tokens):
        token = tokens[i]
        if token.type == "table_open":
            caption_tokens = []
            # A caption may have explanatory paragraphs before its table.
            # Keep this contiguous group together, but never cross a heading.
            for k in range(len(buffer)-1, -1, -1):
                if buffer[k].type.startswith("heading_"):
                    break
                if (buffer[k].type == "paragraph_open" and k+2 < len(buffer)
                        and buffer[k+1].type == "inline" and buffer[k+2].type == "paragraph_close"
                        and re.match(r"(?:\*\*)?Table\s+(?:S\d+[A-Z]?|\d+)[.,:]", buffer[k+1].content)):
                    caption_tokens = buffer[k:]
                    del buffer[k:]
                    break
            flush()
            j = i + 1
            while tokens[j].type != "table_close":
                j += 1
            selected = tokens[i:j+1]
            ncols = sum(t.type == "th_open" for t in selected)
            blocks.append({"kind": "table", "tokens": caption_tokens+selected,
                           "caption_tokens": caption_tokens, "table_tokens": selected, "columns": ncols})
            i = j + 1
            continue
        if (token.type == "paragraph_open" and i+2 < len(tokens)
                and tokens[i+1].type == "inline"):
            children = tokens[i+1].children or []
            meaningful = [c for c in children if not(c.type == "text" and not c.content.strip())]
            if len(meaningful) == 1 and meaningful[0].type == "image":
                flush()
                im = meaningful[0]
                blocks.append({"kind": "figure", "source": im.attrGet("src"), "caption": im.content})
                i += 3
                continue
        buffer.append(token)
        i += 1
    flush()
    return blocks


def story_document(source, landscape=False, table=False):
    rect = LANDSCAPE if landscape else PORTRAIT
    content = fitz.Rect(MARGIN, MARGIN+5, rect.width-MARGIN, rect.height-MARGIN-12)
    css = CSS + ("body { font-size: 9pt; }" if table else "")
    story = fitz.Story(html=safe_html(source), user_css=css, archive=fitz.Archive(str(PAPER)))
    def rectfn(number, filled):
        if number > 100:
            raise RuntimeError("Pagination exceeded safety bound; inspect overlarge row/object")
        return rect, content, None
    stream = io.BytesIO()
    writer = fitz.DocumentWriter(stream)
    story.write(writer, rectfn)
    writer.close()
    return fitz.open(stream=stream.getvalue(), filetype="pdf")


def table_documents(block, landscape=False):
    """Paginate whole rows with a repeated caption and header on each page."""
    selected = block["table_tokens"]
    first = next(i for i, t in enumerate(selected) if t.type == "tbody_open")
    last = next(i for i, t in enumerate(selected) if t.type == "tbody_close")
    prefix, suffix = selected[:first+1], selected[last:]
    rows, i = [], first+1
    while i < last:
        assert selected[i].type == "tr_open"
        j = i+1
        while selected[j].type != "tr_close":
            j += 1
        rows.append(selected[i:j+1])
        i = j+1
    caption = MD.renderer.render(block["caption_tokens"], MD.options, {})
    rect = LANDSCAPE if landscape else PORTRAIT
    content = fitz.Rect(MARGIN, MARGIN+5, rect.width-MARGIN, rect.height-MARGIN-12)

    def markup(start, count):
        tokens = prefix + [t for row in rows[start:start+count] for t in row] + suffix
        rendered = MD.renderer.render(tokens, MD.options, {})
        # The seven-column full condition table has six same-format numeric
        # columns. Explicit widths prevent automatic layout giving all spare
        # width to the final column and crowding the other five values.
        if block["columns"] == 7:
            widths = iter([24] + [76/6]*6)
            rendered = re.sub(r"<th(?:\s[^>]*)?>", lambda m: f'<th style="width: {next(widths):.4f}%;">', rendered)
        continued = '<p class="caption">Continued; column meanings unchanged.</p>' if start else ""
        return caption + continued + rendered

    def fits(source):
        story = fitz.Story(html=safe_html(source), user_css=CSS+"body { font-size: 9pt; }",
                           archive=fitz.Archive(str(PAPER)))
        more, filled = story.place(content)
        return not more

    def normal(value):
        return re.sub(r"[\s\u200b\u00ad]+", "", unicodedata.normalize("NFKC", value))

    output, page_checks, start = [], [], 0
    while start < len(rows):
        low, high, count = 1, len(rows)-start, 0
        while low <= high:
            middle = (low+high)//2
            if fits(markup(start, middle)):
                count, low = middle, middle+1
            else:
                high = middle-1
        if not count:
            raise RuntimeError("One table row does not fit at 9 pt; inspect source/layout")
        piece = story_document(markup(start, count), landscape=landscape, table=True)
        assert len(piece) == 1, "A table row unexpectedly split after layout measurement"
        extracted = normal(piece[0].get_text())
        cursor, checked = 0, 0
        for row in rows[start:start+count]:
            for token in row:
                if token.type != "inline":
                    continue
                plain = "".join(c.content if c.type in {"text", "code_inline"} else
                                " " if c.type in {"softbreak", "hardbreak"} else ""
                                for c in token.children or [])
                expected = normal(plain)
                if not expected:
                    continue
                location = extracted.find(expected, cursor)
                assert location >= 0, f"Table cell absent or out of order in extracted PDF: {plain}"
                cursor = location+len(expected)
                checked += 1
        page_checks.append({"first_data_row": start+1, "last_data_row": start+count,
                            "extracted_cells_in_source_order": checked,
                            "header_repeated": True, "complete_rows_only": True})
        output.append(piece)
        start += count
    assert sum(p["last_data_row"]-p["first_data_row"]+1 for p in page_checks) == len(rows)
    return output, {"data_row_count": len(rows), "pages": page_checks,
                    "all_cells_extracted_in_source_order": True}


def add_figure(doc, block, source_path):
    image_path = (source_path.parent / block["source"]).resolve()
    assert image_path.is_file() and image_path.is_relative_to(PAPER), image_path
    caption = html.escape(block["caption"])
    if not caption:
        raise ValueError("A figure lacks its caption")
    content_w = PORTRAIT.width - 2*MARGIN
    max_picture_width = min(content_w, 511.2)  # 180.34 mm publication width.
    css = CSS + "body { font-size: 9pt; line-height: 1.13; } p { text-align: left; }"
    caption_html = f'<p class="caption">{caption}</p>'
    measure = fitz.Story(html=caption_html, user_css=css)
    more, filled = measure.place(fitz.Rect(0, 0, content_w, 1500))
    assert not more
    caption_h = fitz.Rect(filled).height + 3
    vec = image_path.with_suffix(".pdf")
    asset = fitz.open(vec) if vec.exists() else fitz.open(image_path)
    if not vec.exists():
        asset = fitz.open(stream=asset.convert_to_pdf(), filetype="pdf")
    aspect = asset[0].rect.height / asset[0].rect.width
    available_h = PORTRAIT.height - 2*MARGIN - 18 - caption_h - 12
    width = min(max_picture_width, available_h/aspect)
    height = width*aspect
    native_fonts = [span["size"] for item in asset[0].get_text("dict")["blocks"] if item["type"] == 0
                    for line in item["lines"] for span in line["spans"] if span["text"].strip()]
    min_font = min(native_fonts)*width/asset[0].rect.width if native_fonts else None
    if re.match(r"fig(?:09|10|11|12)_", image_path.name) and min_font is not None:
        assert min_font >= 8, f"Frame plate must retain >=8 pt type: {image_path.name}: {min_font}"
    left = (PORTRAIT.width-width)/2
    image_rect = fitz.Rect(left, MARGIN+4, left+width, MARGIN+4+height)
    page = doc.new_page(width=PORTRAIT.width, height=PORTRAIT.height)
    page.show_pdf_page(image_rect, asset, 0)
    caption_rect = fitz.Rect(MARGIN, image_rect.y1+9, PORTRAIT.width-MARGIN,
                            PORTRAIT.height-MARGIN-12)
    spare, scale = page.insert_htmlbox(caption_rect, caption_html, css=css, scale_low=1)
    assert spare >= 0 and scale == 1, f"Caption did not fit: {image_path.name}"
    return {"kind": "figure", "page": len(doc), "source": rel(image_path),
            "source_sha256": sha(image_path), "embedded_pdf": rel(vec) if vec.exists() else None,
            "embedded_pdf_sha256": sha(vec) if vec.exists() else None,
            "display_width_mm": width/72*25.4, "display_height_mm": height/72*25.4,
            "uniform_scale": width/asset[0].rect.width,
            "minimum_embedded_text_font_pt": min_font,
            "caption_font_pt": 9, "caption": block["caption"],
            "image_rect": list(image_rect), "caption_rect": list(caption_rect),
            "no_crop": True, "caption_scale": scale}


def draw_running_labels(doc, label):
    for i, page in enumerate(doc):
        page.insert_text((MARGIN, 19), label, fontsize=7.1, color=(.36,.39,.42))
        page.insert_text((page.rect.width-MARGIN-48, page.rect.height-17),
                         f"{i+1} / {len(doc)}", fontsize=7.5, color=(.36,.39,.42))


def check_document(doc):
    records, issues = [], []
    for i, page in enumerate(doc):
        outside = []
        for b in page.get_text("dict")["blocks"]:
            if b["type"] != 0:
                continue
            for line in b["lines"]:
                for span in line["spans"]:
                    r = fitz.Rect(span["bbox"])
                    if r.x0 < -.5 or r.y0 < -.5 or r.x1 > page.rect.width+.5 or r.y1 > page.rect.height+.5:
                        outside.append(span["text"])
        text = page.get_text()
        issues += [{"page": i+1, "kind": "off_page_text", "text": x} for x in outside]
        issues += [{"page": i+1, "kind": "replacement_glyph"}] if "\ufffd" in text else []
        records.append({"page": i+1, "width_pt": page.rect.width, "height_pt": page.rect.height,
                        "text_characters": len(text), "off_page_text_spans": len(outside),
                        "image_count": len(page.get_images()), "orientation": "landscape" if page.rect.width > page.rect.height else "portrait"})
    return records, issues


def build(source_path, output_name):
    text = source_path.read_text()
    source_digest = hashlib.sha256(text.encode()).hexdigest()
    tokens = MD.parse(text)
    blocks = tokens_to_blocks(tokens)
    doc = fitz.open()
    records = []
    for block in blocks:
        if block["kind"] == "figure":
            records.append(add_figure(doc, block, source_path))
        else:
            markup = MD.renderer.render(block["tokens"], MD.options, {})
            if not re.sub(r"<[^>]+>", "", markup).strip():
                continue
            landscape = block["kind"] == "table" and block["columns"] >= 7
            start = len(doc)+1
            table_check = None
            if block["kind"] == "table":
                pieces, table_check = table_documents(block, landscape=landscape)
                for piece in pieces:
                    doc.insert_pdf(piece)
            else:
                piece = story_document(markup, landscape=landscape)
                doc.insert_pdf(piece)
            records.append({"kind": block["kind"], "first_page": start, "last_page": len(doc),
                            "columns": block.get("columns"), "landscape": landscape,
                            "repeated_table_headers": block["kind"] == "table",
                            "table_content_check": table_check})
    label = "MISE v0.5 | " + ("SUPPLEMENT | AUTHOR REVIEW" if "supplement" in source_path.name else "MANUSCRIPT | AUTHOR REVIEW")
    draw_running_labels(doc, label)
    doc.set_metadata({"title": "MISE v0.5 author-review manuscript" if "supplement" not in source_path.name else "MISE v0.5 author-review supplement",
                      "author": "", "creator": "Deterministic v0.5 Markdown formatter", "producer": "PyMuPDF",
                      "creationDate": "", "modDate": ""})
    pages, issues = check_document(doc)
    if issues:
        raise RuntimeError(json.dumps(issues, indent=2))
    DEST.mkdir(parents=True, exist_ok=True)
    output = DEST / output_name
    assert sha(source_path) == source_digest, "Source changed during rendering; rebuild from the new source"
    doc.save(output, garbage=4, deflate=True, no_new_id=True)
    render_dir = QA / ("supplement" if "supplement" in source_path.name else "manuscript")
    render_dir.mkdir(parents=True, exist_ok=True)
    # Every page is rendered for human visual QA, not merely file-existence checking.
    for i, page in enumerate(doc):
        page.get_pixmap(matrix=fitz.Matrix(1.3, 1.3), alpha=False).save(render_dir / f"page-{i+1:03d}.png")
    # Remove only this renderer's superseded page previews from its new v0.5 folder.
    for prior in render_dir.glob("page-*.png"):
        if re.fullmatch(r"page-\d{3}\.png", prior.name) and int(prior.stem[5:]) > len(doc):
            prior.unlink()
    for prior in render_dir.glob("contact-*.png"):
        if re.fullmatch(r"contact-\d{3}-\d{3}\.png", prior.name):
            prior.unlink()
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    for start in range(0, len(doc), 8):
        end = min(start+8, len(doc))
        contact = Image.new("RGB", (1280, 960), "#e9ecef")
        painter = ImageDraw.Draw(contact)
        for offset, number in enumerate(range(start, end)):
            im = Image.open(render_dir / f"page-{number+1:03d}.png")
            im.thumbnail((300, 435))
            x, y = (offset%4)*320+10, (offset//4)*480+30
            contact.paste(im, (x,y))
            painter.text((x,y-24), f"Page {number+1}", font=font, fill="#212529")
        contact.save(render_dir / f"contact-{start+1:03d}-{end:03d}.png")
    audit = {"source": rel(source_path), "source_sha256": source_digest, "pdf": rel(output),
             "pdf_sha256": sha(output), "page_count": len(doc), "blocks": records,
             "pages": pages, "mechanical_checks": {"off_page_text": 0, "replacement_glyphs": 0},
             "rendered_page_directory": rel(render_dir), "visual_review_required": True,
             "scientific_computation": "none; formatting only", "renderer": fitz.__doc__.splitlines()[0],
             "pagination_note": "Figures and tables on dedicated review pages; body prose retained in order. Landscape pages preserve wide table readability.",
             "citation_link_note": "Visible citation and evidence labels retained; Markdown contains authoritative relative links. Fragment links are not recreated across independently paginated chunks."}
    (PAPER / "revision_v05" / ("PDF_SUPPLEMENT_BUILD_AUDIT.json" if "supplement" in source_path.name else "PDF_MANUSCRIPT_BUILD_AUDIT.json")).write_text(json.dumps(audit, indent=2, ensure_ascii=False)+"\n")
    return audit


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--document", choices=["manuscript", "supplement", "both"], default="both")
    args = parser.parse_args()
    outputs = []
    for kind in ["manuscript", "supplement"]:
        if args.document not in [kind, "both"]:
            continue
        source = PAPER / f"mise-{kind}-v0.5.md"
        outputs.append(build(source, f"mise-{kind}-v0.5-author-review.pdf"))
    print(json.dumps([{k:v for k,v in a.items() if k in {"pdf", "pdf_sha256", "page_count", "source_sha256"}} for a in outputs], indent=2))


if __name__ == "__main__":
    main()
