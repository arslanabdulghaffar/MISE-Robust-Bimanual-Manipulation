"""Audit publication v0.2 without running research code or modifying evidence.

Only publication-sources-v0.2.json and publication-audit-v0.2.json are written.
Existing Python dependencies are used for PDF, PNG, SVG and Markdown inspection.
The audit intentionally does not hash itself; the source index does not hash
the audit or package outputs, avoiding circular provenance dependencies.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import html
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from markdown_it import MarkdownIt
from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
BASE_SHA = "c9e89153fe4fcde1afa4720f800f681efcbad108"
SELF = "paper/scripts/verify_publication_v02.py"
SOURCES_OUTPUT = "paper/publication-sources-v0.2.json"
AUDIT_OUTPUT = "paper/publication-audit-v0.2.json"
MANUSCRIPT = "paper/mise-manuscript-v0.2.md"
PREVIOUS = "paper/mise-manuscript-v0.1.md"
INDEX = "paper/publication-index-v0.2.md"
ARCHIVE = "artifacts/research/paper_evidence_archive_manifest.json"
PREEXISTING_UNRELATED = {
    "p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
    "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
    "update_final_gui.py", "web/src/App.tsx.bak-final-gui",
}
FIGURES = ["figure-a-recovery", "figure-b-handoff", "figure-c-vla-generalization",
           "figure-d-offline-ood", "figure-e-clean-closed-loop", "figure-f-contrast-boundary",
           "figure-g-task-montage"]
TABLES = ["table-1-roles", "table-2-recovery", "table-3-robustness",
          "table-4-vla", "table-5-closed-loop", "table-6-intel"]
MANIFESTS = [f"paper/figures/v0.2/{s}.provenance.json" for s in FIGURES] + [
    f"paper/tables/v0.2/{s}.provenance.json" for s in TABLES] + [
    "paper/drawio-specifications-v0.2.provenance.json"]


def digest(content):
    return hashlib.sha256(content).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def finite_json(path):
    def bad_constant(value):
        raise ValueError(f"Non-finite JSON constant: {value}")
    data = json.loads(path.read_text(), parse_constant=bad_constant)
    def visit(value):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("Non-finite JSON number")
        if isinstance(value, dict):
            for child in value.values(): visit(child)
        elif isinstance(value, list):
            for child in value: visit(child)
    visit(data)
    return data


def normalized_heading(text):
    # GitHub-style heading IDs; duplicate suffixes are handled by anchors().
    text = html.unescape(re.sub(r"<[^>]*>", "", text)).lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def markdown_tokens(text):
    return MarkdownIt("commonmark").parse(text)


def anchors(text):
    result = set(re.findall(r"\b(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", text))
    counts = Counter()
    tokens = markdown_tokens(text)
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            children = tokens[index+1].children or []
            plain = "".join(t.content for t in children if t.type in {"text","code_inline","html_inline"})
            base = normalized_heading(plain)
            suffix = counts[base]
            counts[base] += 1
            result.add(base if suffix == 0 else f"{base}-{suffix}")
    return result


def markdown_destinations(text):
    destinations = []
    for token in markdown_tokens(text):
        for child in token.children or []:
            if child.type == "link_open": destinations.append(child.attrGet("href"))
            elif child.type == "image": destinations.append(child.attrGet("src"))
    return destinations


class Auditor:
    def __init__(self):
        self.errors, self.warnings = [], []
        self.entries, self.source_union, self.json_checked = {}, {}, set()
        self.frozen_checks, self.output_checks, self.code_checks = [], [], []
        self.verified_outputs = set()
        for record in git("ls-tree", "-r", "-z", BASE_SHA).split(b"\0"):
            if not record: continue
            metadata, path = record.split(b"\t", 1)
            mode, kind, oid = metadata.decode().split()
            self.entries[path.decode()] = {"mode": mode, "kind": kind, "git_object": oid}

    def check(self, condition, message):
        if not condition: self.errors.append(message)
        return bool(condition)

    def record_file(self, relative):
        path = ROOT / relative
        if not self.check(path.is_file(), f"Missing file: {relative}"):
            return None
        content = path.read_bytes()
        return {"path": relative, "sha256": digest(content), "bytes": len(content)}

    def json_file(self, relative):
        try:
            value = finite_json(ROOT / relative)
            self.json_checked.add(relative)
            return value
        except (OSError, ValueError) as exc:
            self.errors.append(f"JSON validation {relative}: {exc}")
            return None

    def frozen(self, relative, expected=None):
        record = self.record_file(relative)
        if record is None: return None
        entry = self.entries.get(relative)
        if not self.check(entry is not None and entry["kind"] == "blob", f"Input absent from frozen blob tree: {relative}"):
            return record
        content = (ROOT / relative).read_bytes()
        blob = hashlib.sha1(b"blob "+str(len(content)).encode()+b"\0"+content).hexdigest()
        self.check(blob == entry["git_object"], f"Frozen source bytes changed: {relative}")
        if expected is not None:
            self.check(record["sha256"] == expected, f"Source SHA-256 mismatch: {relative}")
        if relative.endswith(".json") and relative not in self.json_checked:
            self.json_file(relative)
        return {**record, "base_git_blob": entry["git_object"]}

    def add_source(self, relative, expected, use):
        if relative not in self.source_union:
            record = self.frozen(relative, expected)
            if record is None: return
            self.source_union[relative] = {**record, "uses": []}
        else:
            if expected is not None:
                self.check(self.source_union[relative]["sha256"] == expected,
                           f"Inconsistent source hashes across uses: {relative}")
        if use not in self.source_union[relative]["uses"]:
            self.source_union[relative]["uses"].append(use)

    def output(self, record, manifest):
        relative = record.get("path")
        if not self.check(isinstance(relative,str) and relative.startswith("paper/"),
                          f"Invalid output path in {manifest}: {relative}"): return
        actual = self.record_file(relative)
        if actual is None: return
        self.check(actual["sha256"] == record.get("sha256"), f"Output hash mismatch: {relative} ({manifest})")
        if "bytes" in record:
            self.check(actual["bytes"] == record["bytes"], f"Output byte length mismatch: {relative}")
        self.output_checks.append({**actual, "manifest": manifest})
        self.verified_outputs.add(relative)

    def code_identity(self, record, manifest, role):
        if isinstance(record,str):
            actual = self.record_file(record)
            if actual is not None:
                self.code_checks.append({**actual, "manifest":manifest,"role":role,
                                         "verification":"Current identity recorded; manifest supplies no expected digest"})
                self.warnings.append(f"{manifest} supplies {role} path without an expected SHA-256")
            return
        relative = record.get("path")
        actual = self.record_file(relative)
        if actual is None: return
        self.check(actual["sha256"] == record.get("sha256"), f"{role} hash mismatch: {relative} ({manifest})")
        self.code_checks.append({**actual,"manifest":manifest,"role":role,"verification":"Matches manifest SHA-256"})

    def manifests(self):
        found = {p.relative_to(ROOT).as_posix() for p in (ROOT/"paper").rglob("*.provenance.json")}
        self.check(found == set(MANIFESTS), f"Expected exactly 14 asset manifests; missing={sorted(set(MANIFESTS)-found)}, unexpected={sorted(found-set(MANIFESTS))}")
        results=[]
        for relative in MANIFESTS:
            d=self.json_file(relative)
            if d is None: continue
            before=len(self.errors)
            self.check(d.get("frozen_research_head") == BASE_SHA, f"Wrong frozen base: {relative}")
            self.check(d.get("version") == "0.2", f"Wrong version: {relative}")
            self.check(d.get("new_experiments") is False, f"Missing no-new-experiments declaration: {relative}")
            sources=d.get("sources", d.get("source_files", []))
            self.check(bool(sources), f"No sources: {relative}")
            for src in sources:
                self.check(bool(src.get("fields")), f"Missing source selectors: {relative}: {src.get('path')}")
                self.check(bool(src.get("sample_units")), f"Missing source units: {relative}: {src.get('path')}")
                self.check("transformations" in src, f"Missing source transformations: {relative}: {src.get('path')}")
                self.add_source(src["path"],src.get("sha256"),{
                    "use":"asset extraction", "asset":d.get("asset","manual-figures-1-2"),
                    "manifest":relative, "selectors":src.get("fields"),
                    "units":src.get("sample_units"),"transformations":src.get("transformations"),
                })
            for ref in d.get("referenced_condition_artifacts",[]):
                self.add_source(ref["artifact"],ref.get("sha256"),{
                    "use":"retained offline condition artifact", "asset":d.get("asset"),
                    "manifest":relative,"condition_id":ref.get("condition_id"),
                    "selectors":"Entire retained condition record; selected fields specified in the aggregate source use",
                    "units":"Dependent frame–command records on shared source trajectories",
                    "transformations":["Hash/provenance validation only; no inference or new condition generation"],
                })
            outputs=d.get("outputs", [])+d.get("supporting_outputs", [])
            if "output" in d: outputs.append(d["output"])
            for out in outputs: self.output(out,relative)
            if "generator" in d:
                self.code_identity(d["generator"],relative,"generator")
                if isinstance(d["generator"],dict) and "helper_path" in d["generator"]:
                    self.code_identity({"path":d["generator"]["helper_path"],"sha256":d["generator"].get("helper_sha256")},relative,"helper")
            else:
                self.check(relative == "paper/drawio-specifications-v0.2.provenance.json", f"Missing asset generator: {relative}")
            if "helper" in d: self.code_identity(d["helper"],relative,"helper")
            results.append({**self.record_file(relative),"source_uses":len(sources),"declared_outputs":len(outputs),
                            "valid":len(self.errors)==before})
        return results

    def formats(self):
        results=[]
        for stem in FIGURES:
            row={"figure":stem}
            for extension in ["svg","pdf","png"]:
                relative=f"paper/figures/v0.2/{stem}.{extension}"
                self.check(relative in self.verified_outputs, f"Required figure output not manifest-verified: {relative}")
                try:
                    path=ROOT/relative
                    if extension == "svg":
                        root=ET.parse(path).getroot()
                        self.check(root.tag == "{http://www.w3.org/2000/svg}svg", f"Not an SVG root: {relative}")
                        row["svg"]={"parse":"valid XML/SVG","width":root.get("width"),"height":root.get("height"),"viewBox":root.get("viewBox")}
                    elif extension == "pdf":
                        reader=PdfReader(path,strict=True)
                        self.check(len(reader.pages)==1,f"PDF must have one page: {relative}")
                        row["pdf"]={"pages":len(reader.pages),"media_box_points":[float(v) for v in reader.pages[0].mediabox]}
                    else:
                        with Image.open(path) as im:
                            im.verify()
                        with Image.open(path) as im:
                            self.check(im.format=="PNG" and min(im.size)>0,f"Invalid PNG size/format: {relative}")
                            row["png"]={"dimensions_pixels":list(im.size),"mode":im.mode,"format":im.format}
                except Exception as exc:
                    self.errors.append(f"Format validation {relative}: {exc}")
            results.append(row)
        for stem in TABLES:
            for extension in ["md","json"]:
                relative=f"paper/tables/v0.2/{stem}.{extension}"
                self.check(relative in self.verified_outputs,f"Required table output not manifest-verified: {relative}")
                if extension=="json": self.json_file(relative)
        return results

    def manuscript(self):
        old=git("show",f"{BASE_SHA}:{PREVIOUS}").decode()
        new=(ROOT/MANUSCRIPT).read_text()
        def between(text,start,end): return text.split(start,1)[1].split(end,1)[0]
        old_sections="## 1. Introduction"+between(old,"## 1. Introduction","## References")
        new_sections="## 1. Introduction"+between(new,"## 1. Introduction","## 4. Experimental Setup")
        old_contributions=between(old,"The paper makes four contributions:","\nThe scope is")
        new_contributions=between(new,"The paper makes four contributions:","\nThe scope is")
        checks={"title_identical":old.splitlines()[0]==new.splitlines()[0],
                "sections_1_to_3_byte_identical":old_sections.encode()==new_sections.encode(),
                "four_contributions_byte_identical":old_contributions.encode()==new_contributions.encode(),
                "hypothesis_byte_identical":between(old,"The central hypothesis is as follows:","\n\nThe paper makes") == between(new,"The central hypothesis is as follows:","\n\nThe paper makes"),
                "no_abstract_or_conclusion_heading":not re.search(r"^#{1,6}\s+(?:\d+[.]?\s+)?(?:Abstract|Conclusions?)\b",new,re.M|re.I),
                "experimental_setup_present":"## 4. Experimental Setup" in new,
                "results_present":"## 5. Results" in new,
                "nine_results_subsections":len(re.findall(r"^### 5\.\d+\. ",new,re.M))==9}
        for key,value in checks.items(): self.check(value,f"Manuscript contract failed: {key}")
        checks["frozen_sections_sha256"]=digest(old_sections.encode())
        checks["frozen_contributions_sha256"]=digest(old_contributions.encode())
        checks["manuscript_sha256"]=digest(new.encode())
        return checks

    def links_and_placeholders(self):
        self.check((ROOT/INDEX).is_file(),f"Missing publication index: {INDEX}")
        checked,external,markdown_files=[],0,[]
        for path in sorted((ROOT/"paper").rglob("*.md")):
            relative=path.relative_to(ROOT).as_posix()
            if relative in self.entries: continue
            markdown_files.append(relative)
            text=path.read_text()
            leftovers=re.findall(r"<!--\s*V02_TABLES\s*-->|\bTODO\b|\bTBD\b|\bFIXME\b|\[INSERT\b|\{\{[^}]+\}\}",text)
            self.check(not leftovers,f"Unfinished placeholders in {relative}: {leftovers}")
            for destination in markdown_destinations(text):
                parsed=urlsplit(destination)
                if parsed.scheme or parsed.netloc:
                    external+=1
                    continue
                target=(path.parent/unquote(parsed.path)).resolve() if parsed.path else path
                try: target_relative=target.relative_to(ROOT).as_posix()
                except ValueError:
                    self.errors.append(f"Local link outside repository: {relative}: {destination}");continue
                # The audit file is created at the end of this check. It is an intentional forward link.
                exists=target.exists() or target_relative in {SOURCES_OUTPUT,AUDIT_OUTPUT}
                self.check(exists,f"Broken local link: {relative}: {destination}")
                anchor_ok=None
                if parsed.fragment and target.suffix.lower()==".md" and target.is_file():
                    anchor_ok=unquote(parsed.fragment) in anchors(target.read_text())
                    self.check(anchor_ok,f"Broken Markdown anchor: {relative}: {destination}")
                checked.append({"from":relative,"destination":destination,"target":target_relative,
                                "exists":exists,"anchor_valid":anchor_ok})
                if relative==MANUSCRIPT and target_relative in self.entries and self.entries[target_relative]["kind"]=="blob":
                    self.add_source(target_relative,None,{
                        "use":"manuscript citation/record", "manuscript":MANUSCRIPT,"link":destination,
                        "selectors":"Linked frozen record/document; exact extraction selectors, where applicable, are retained in asset use entries",
                        "units":"Source-defined; this hyperlink creates no statistical observation",
                        "transformations":["Citation identity and frozen byte verification only"],
                    })
        return {"new_markdown_files":markdown_files,"local_link_occurrences":len(checked),
                "external_link_occurrences_not_requested":external,
                "scope":"New publication Markdown only; external references are not fetched. Frozen Sections 1–3 are compared verbatim.",
                "checks":checked}

    def archive(self):
        manifest=self.json_file(ARCHIVE)
        if manifest is None:return {}
        self.add_source(ARCHIVE,None,{"use":"historical evidence archive integrity receipt","selectors":"files[*].{path,bytes,sha256,group}",
                                     "units":"78 original archived text records","transformations":["Byte-count and SHA-256 verification against manifest and frozen Git tree"]})
        files=manifest["files"]
        self.check(len(files)==78,f"Expected 78 archive records, found {len(files)}")
        checked=[]
        for record in files:
            self.add_source(record["path"],record["sha256"],{
                "use":"archived numerical/provenance evidence", "archive_manifest":ARCHIVE,"archive_group":record.get("group"),
                "selectors":"Whole unchanged original text record; not a newly extracted numerical claim",
                "units":"Source-defined historical record", "transformations":["Hash and byte-count validation only; no replay or weight loading"],
            })
            actual=self.source_union.get(record["path"])
            if actual:
                self.check(actual["bytes"]==record["bytes"],f"Archive length mismatch: {record['path']}")
                checked.append({k:actual[k] for k in ["path","sha256","bytes"]})
        return {"manifest":ARCHIVE,"records_checked":len(checked),"total_bytes":sum(r["bytes"] for r in checked),"records":checked}

    def repository(self):
        blobs,submodules,changed=[],[],[]
        for relative,entry in sorted(self.entries.items()):
            path=ROOT/relative
            if entry["kind"]=="commit":
                try: current=subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],cwd=ROOT).decode().strip()
                except subprocess.CalledProcessError: current=None
                self.check(current==entry["git_object"],f"Submodule revision changed: {relative}")
                submodules.append({"path":relative,"base_commit":entry["git_object"],"current_commit":current})
                continue
            try:
                content=os.readlink(path).encode() if entry["mode"]=="120000" else path.read_bytes()
                blob=hashlib.sha1(b"blob "+str(len(content)).encode()+b"\0"+content).hexdigest()
                same=blob==entry["git_object"]
                mode_ok=True
                if entry["mode"] in {"100644","100755"}:
                    mode_ok=bool(path.stat().st_mode&stat.S_IXUSR)==(entry["mode"]=="100755")
                if not same or not mode_ok: changed.append({"path":relative,"bytes_match":same,"executable_mode_matches":mode_ok})
                blobs.append({"path":relative,"git_blob":blob,"bytes":len(content)})
            except OSError as exc: changed.append({"path":relative,"error":str(exc)})
        self.check(not changed,f"Pre-existing tracked files changed: {changed}")
        visible=set(p.decode() for p in git("ls-files","--others","--exclude-standard","-z").split(b"\0") if p)
        index_paths=set(p.decode() for p in git("ls-files","-z").split(b"\0") if p)
        new_visible=(visible|index_paths)-set(self.entries)
        outside=sorted(p for p in new_visible if not p.startswith("paper/") and p not in PREEXISTING_UNRELATED)
        self.check(not outside,f"Unexpected Git-visible new files outside paper: {outside}")
        unrelated_present=sorted(visible&PREEXISTING_UNRELATED)
        self.check(not (index_paths&PREEXISTING_UNRELATED),
                   f"Unrelated allowlisted files must not be indexed/staged: {sorted(index_paths&PREEXISTING_UNRELATED)}")
        return {"base_tracked_entries":len(self.entries),"blob_files_checked":len(blobs),
                "blob_file_total_bytes":sum(b["bytes"] for b in blobs),
                "all_base_blob_bytes_and_modes_unchanged":not changed,"changed_base_entries":changed,
                "submodules":submodules,"unexpected_new_paths_outside_paper":outside,
                "preexisting_unrelated_untracked_paths_not_opened":unrelated_present,
                "unrelated_path_portability":"Allowlisted unrelated personal files may be absent in a fresh checkout; if present they must remain untracked and are never opened or included in the package.",
                "new_path_scope":"Git-visible untracked plus indexed paths; ignored pre-existing research assets are not relabeled as newly created. Six unrelated files are listed by path only, not opened or hashed.",
                "base_blob_inventory_sha256":digest(json.dumps(blobs,sort_keys=True,separators=(",",":")).encode())}

    def package(self):
        files=[]
        visible={p.decode() for p in git("ls-files","--others","--exclude-standard","-z").split(b"\0") if p}
        indexed={p.decode() for p in git("ls-files","-z").split(b"\0") if p}
        # Match the staging inventory. Ignored interpreter caches are not publication
        # artifacts and are neither inspected nor deleted by this verifier.
        for relative in sorted(visible|indexed):
            if not relative.startswith("paper/"):continue
            if relative in self.entries or relative==AUDIT_OUTPUT:continue
            if relative.endswith(".json") and relative not in self.json_checked:self.json_file(relative)
            files.append(self.record_file(relative))
        self.check(not any("__pycache__" in r["path"] or r["path"].endswith(".pyc") for r in files),"Bytecode cache included in publication package")
        return {"files":files,"files_hashed_excluding_audit":len(files),"total_bytes_excluding_audit":sum(f["bytes"] for f in files),
                "inventory_scope":"Git-visible untracked plus indexed publication paths, excluding frozen base entries and the audit itself; ignored caches are not staged package files.",
                "cycle_policy":"Audit excludes its own bytes. Source index contains source identities/uses and verifier identity, but no audit or package-output digest. All other new publication files are hashed here."}

    def write(self,relative,data):
        if relative not in {SOURCES_OUTPUT,AUDIT_OUTPUT}:raise ValueError("Output outside verifier ownership")
        if relative in self.entries:raise ValueError("Refusing to overwrite frozen evidence")
        # Publication-only machine outputs, never an old artifact or unrelated file.
        (ROOT/relative).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n")

    def run(self):
        manifests=self.manifests()
        formats=self.formats()
        manuscript=self.manuscript()
        links=self.links_and_placeholders()
        archive=self.archive()
        repository=self.repository()
        verifier=self.record_file(SELF)
        source_index={"schema":"mise.publication.source-union.v0.2","version":"0.2",
                      "frozen_research_head":BASE_SHA,"new_experiments":False,"verifier":verifier,
                      "source_files":len(self.source_union),"source_uses":sum(len(v["uses"]) for v in self.source_union.values()),
                      "scope":"Union of per-asset exact extraction sources, explicitly referenced condition records, frozen manuscript citation targets, and all 78 archived evidence records.",
                      "sources":[self.source_union[k] for k in sorted(self.source_union)]}
        self.write(SOURCES_OUTPUT,source_index)
        package=self.package()
        audit={"schema":"mise.publication.audit.v0.2","version":"0.2","frozen_research_head":BASE_SHA,
               "new_experiments":False,"verifier":verifier,"status":"passed" if not self.errors else "failed",
               "errors":self.errors,"warnings":self.warnings,
               "counts":{"asset_manifests":len(manifests),"figures":len(FIGURES),"figure_formats":3,
                         "tables":len(TABLES),"manual_diagram_specifications":2,"frozen_source_files":len(self.source_union),
                         "source_uses":source_index["source_uses"],"finite_json_files_checked":len(self.json_checked)},
               "source_index":self.record_file(SOURCES_OUTPUT),"asset_manifests":manifests,
               "declared_output_hash_checks":self.output_checks,"generator_and_helper_checks":self.code_checks,
               "figure_format_checks":formats,"manuscript_contract":manuscript,"markdown_links":links,
               "historical_archive":archive,"repository_integrity":repository,"publication_package":package,
               "limits":["This integrity audit does not execute statistical generators, robotics code, models, simulations, or experiments.",
                         "Exact selectors are preserved from asset manifests; this audit verifies identity/format and does not independently reinterpret every selector or reproduce every numerical result.",
                         "External websites are not fetched; copied literature references retain frozen prior QA.",
                         "Figure readability requires the recorded human visual inspections; XML/PDF/PNG parsing is not a substitute.",
                         "Ignored filesystem content and the six unrelated pre-existing untracked files are not claimed to be exhaustively audited."]}
        self.write(AUDIT_OUTPUT,audit)
        print(json.dumps({"status":audit["status"],"errors":self.errors,"warnings":self.warnings,"counts":audit["counts"],
                          "source_index":self.record_file(SOURCES_OUTPUT),"audit":self.record_file(AUDIT_OUTPUT),
                          "repository_blob_files":repository["blob_files_checked"],"package_files_excluding_audit":package["files_hashed_excluding_audit"]},indent=2))
        return 0 if not self.errors else 1


if __name__=="__main__":
    raise SystemExit(Auditor().run())
