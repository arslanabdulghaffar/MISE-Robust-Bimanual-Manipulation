#!/usr/bin/env python3
"""Verify the v0.4 author-review package without executing experimental code.

Only the new manuscript-audit-v0.4.json is written. Prior audits, manuscripts,
generators, figures, tables, research records, and checkpoints are read-only.
Run: python3 -B paper/scripts/verify_manuscript_v04.py
"""
from __future__ import annotations

from collections import Counter
import base64
import difflib
import hashlib
import html
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import statistics
import subprocess
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from markdown_it import MarkdownIt
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BASE = "bbb4d8803c431d1048e3f014aab701ea78c98f79"
SELF = "paper/scripts/verify_manuscript_v04.py"
AUDIT = "paper/manuscript-audit-v0.4.json"
OLD = "paper/mise-manuscript-v0.3.md"
NEW = "paper/mise-manuscript-v0.4.md"
INVENTORY = "paper/author-review-inventory-v0.4.md"
TABLES = "paper/tables/v0.4/table-inventory.json"
FIGURES = "paper/figures/v0.4/figure-manifest.json"
LAYOUT = "paper/figure-layout-audit-v0.4.json"
REFERENCE = "paper/reference-audit-v0.4.json"
UNRELATED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
             "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
             "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}
GOVERNING = ["docs/research/paper-evidence-matrix.md", "docs/research/paper-claim-ledger.md",
             "docs/research/paper-statistical-audit.md"]
TABLE_STEMS = ["table-2-recovery-main", "table-4-vla-main", "table-5-closed-loop-main",
               "table-s1-roles", "table-s2-recovery", "table-s3-robustness",
               "table-s4-vla", "table-s5-closed-loop", "table-s6-intel"]
OLD_TABLES = {1:"roles",2:"recovery",3:"robustness",4:"vla",5:"closed-loop",6:"intel"}
FIGURE_STEMS = ["figure-a-recovery", "figure-a-s1-recovery-detail", "figure-b1-handoff-readiness",
                "figure-b2-dwell-confirmation", "figure-c-vla-generalization", "figure-c-s1-modality-detail",
                "figure-d1-visual-severity", "figure-d2-language-combined", "figure-d3-class-loss",
                "figure-d4-trajectory-loss", "figure-e-clean-closed-loop", "figure-e-s1-seed-outcomes",
                "figure-e-s2-gate-latency", "figure-f-contrast-boundary", "figure-g-task-montage"]
# Exactly these publication edits and two explicit limitation clarifications
# (with one supporting internal citation) are allowed in §§1–8.
PROSE_EDITS = [
 ("Table 1 identifies each component's observations and authority;", "The component table in Section 3.1 and Supplementary Table S1 identify each component's observations and authority;"),
 ("All publication assets are derived from files already present at research HEAD c9e8915. The new source scripts verify frozen input bytes and write only versioned paper outputs. Each figure/table records source paths, SHA-256 hashes, exact selectors, units, transformations, statistics, and output version.", "The v0.4 publication layouts use only evidence frozen at research HEAD bbb4d88. Publication scripts verify the frozen input bytes and write only new versioned paper outputs. Figure/table provenance records source paths, SHA-256 hashes, extraction fields, units, display transformations, and version; no new experiment or model inference is used."),
 ("Table 2 retains complete estimates and tuples; Figure A emphasizes matched changes and the perturbation boundary rather than duplicating an unpaired ranking.", "Table 2 supplies compact paired evidence, and Supplementary Table S2 retains the expanded estimates and tuples; Figure A shows the recovery context and perturbation boundary."),
 ("Table 3 reports the complete taxonomy; Figure A shows its change with severity.", "Supplementary Table S3 reports the complete taxonomy; Figure A and its supplement show the severity boundary and failure composition."),
 ("Figure B separates this taxonomy", "Supplementary Figure B separates this taxonomy"),
 ("Figure D retains all tested levels", "Supplementary Figure D retains all tested levels"),
 ("Figure E preserves the clean all-call distributions", "The supplement to Figure E preserves the clean all-call distributions"),
 ("Table 6 reports these optional historical component observations", "Supplementary Table S6 reports these historical component observations"),
 ("Its fixed-vocabulary, mean-pooled text representation and boundary-only image observations limit the interpretation of the language and visual diagnostics.", "Its fixed-vocabulary, mean-pooled text representation and boundary-only image observations limit the interpretation of the language and visual diagnostics. Language diversity is limited to the canonical command and fixed instruction/paraphrase templates used in the respective protocols."),
 ("There is no learned recovery policy, general replanning capability, or demonstrated advantage from persistent recovery memory in the reported gate studies. [M1](#m1)–[M4](#m4).", "There is no learned recovery policy, general replanning capability, or demonstrated advantage from persistent recovery memory in the reported gate studies. [M1](#m1)–[M4](#m4), [N5](#n5)."),
 ("Original failed source 62001 was likewise absent from the fixed test records.", "Original failed source 62001 was likewise absent from the fixed test records. The fresh holdout remains within the same nominal task distribution; it is not a test of new tasks, object families, or unrestricted instructions."),
]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def finite_json(path):
    def bad(x): raise ValueError("Non-finite JSON: " + x)
    obj = json.loads((ROOT/path).read_text(), parse_constant=bad)
    def check(value):
        if isinstance(value, float) and not math.isfinite(value): raise ValueError("Non-finite float")
        if isinstance(value, dict):
            for child in value.values(): check(child)
        if isinstance(value, list):
            for child in value: check(child)
    check(obj)
    return obj


def section(text, first, last):
    return first + text.split(first, 1)[1].split(last, 1)[0]


def links(text):
    found = []
    for token in MarkdownIt("commonmark").parse(text):
        for c in token.children or []:
            if c.type == "link_open": found.append(c.attrGet("href"))
            if c.type == "image": found.append(c.attrGet("src"))
    return found


def anchors(text):
    found = set(re.findall(r"\b(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", text))
    tokens = MarkdownIt("commonmark").parse(text)
    counts = Counter()
    for i, token in enumerate(tokens):
        if token.type != "heading_open": continue
        label = "".join(c.content for c in tokens[i+1].children or [] if c.type in {"text", "code_inline", "html_inline"})
        slug = re.sub(r"[^\w\- ]", "", html.unescape(re.sub(r"<[^>]*>", "", label)).lower()).replace(" ", "-")
        count = counts[slug]; counts[slug] += 1
        found.add(slug if not count else f"{slug}-{count}")
    return found


def numbers(text):
    text = re.sub(r"\[[^\]]+\]\([^)]+\)", "", text)
    text = re.sub(r"(?:Supplementary )?(?:Table|Figure) [A-ZS]*\d*(?:\.[0-9]+)?", "", text)
    return re.findall(r"(?<![A-Za-z])[-+−]?\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?", text)


class Audit:
    def __init__(self):
        self.errors = []; self.warnings = []; self.tree = {}; self.identities = {}; self.trace = {}; self.hash_checks = []
        self.expected_new = {SELF, AUDIT, NEW, INVENTORY, TABLES, FIGURES, LAYOUT, REFERENCE,
                             "paper/reference-audit-v0.4.md", "paper/references-v0.4.md",
                             "paper/scripts/build_tables_v04.py", "paper/scripts/build_figures_v04.py"}
        self.expected_new |= {f"paper/tables/v0.4/{s}.{ext}" for s in TABLE_STEMS for ext in ("md", "json", "provenance.json")}
        self.expected_new |= {f"paper/figures/v0.4/{s}.{ext}" for s in FIGURE_STEMS for ext in ("svg", "png", "provenance.json")}
        for raw in git("ls-tree", "-rz", BASE).split(b"\0"):
            if raw:
                meta, name = raw.split(b"\t", 1)
                mode, kind, oid = meta.decode().split()
                self.tree[name.decode()] = {"mode":mode, "kind":kind, "oid":oid}

    def check(self, condition, message):
        if not condition: self.errors.append(message)
        return bool(condition)

    def identity(self, path):
        if path in self.identities: return self.identities[path]
        p = ROOT/path
        if not self.check(p.is_file(), "Missing file: " + path): return None
        b = p.read_bytes()
        record = {"path":path, "sha256":sha(b), "bytes":len(b)}
        if path in self.tree:
            oid = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
            self.check(oid == self.tree[path]["oid"], "Frozen blob changed: " + path)
        self.identities[path] = record
        return record

    def source(self, path, use, fields=None, units=None, transformations=None):
        record = self.identity(path)
        if record is None: return
        if path not in self.trace: self.trace[path] = dict(record, frozen=path in self.tree, uses=[])
        usage = {"use":use, "fields":fields or ["entire file identity"], "units":units or "record/document", "transformations":transformations or []}
        if usage not in self.trace[path]["uses"]: self.trace[path]["uses"].append(usage)

    def expected(self, record, origin):
        actual = self.identity(record["path"])
        if not actual: return
        good = self.check(actual["sha256"] == record["sha256"], f"Hash mismatch from {origin}: {record['path']}")
        if "bytes" in record: good = self.check(actual["bytes"] == record["bytes"], f"Length mismatch from {origin}: {record['path']}") and good
        self.hash_checks.append({"origin":origin, "path":record["path"], "sha256":actual["sha256"], "valid":good})

    def prior(self):
        old = finite_json("paper/publication-audit-v0.2.json")
        self.check(old["status"] == "passed" and not old["errors"], "Frozen v0.2 audit not passed")
        for key in ("source_index", "verifier"): self.expected(old[key], "v0.2:"+key)
        for key, records in [("package",old["publication_package"]["files"]), ("manifests",old["asset_manifests"]),
                             ("outputs",old["declared_output_hash_checks"]), ("generators",old["generator_and_helper_checks"]),
                             ("archive",old["historical_archive"]["records"])]:
            for record in records: self.expected(record, "v0.2:"+key)
        sources = finite_json("paper/publication-sources-v0.2.json")
        for record in sources["sources"]: self.expected(record, "v0.2 source inventory")
        self.expected(sources["verifier"], "v0.2 source inventory")
        prev = finite_json("paper/manuscript-audit-v0.3.json")
        self.check(prev["status"] == "passed" and not prev["errors"], "Frozen v0.3 audit not passed")
        self.expected(prev["validator"], "v0.3 validator")
        for record in prev["new_package_files_excluding_audit"]: self.expected(record, "v0.3 package")
        for record in prev["source_hash_trace"]: self.expected(record, "v0.3 source trace")
        for path in [*GOVERNING, OLD, "paper/manual-review-findings-v0.3.md", "paper/publication-index-v0.2.md",
                     "paper/drawio-specifications-v0.2.md", "paper/publication-audit-v0.2.json",
                     "paper/publication-sources-v0.2.json", "paper/manuscript-audit-v0.3.json", "paper/figure-readability-v0.3.json"]:
            self.source(path, "Frozen governing manuscript/publication record")
        return {"v0_2_status":old["status"], "v0_3_status":prev["status"],
                "source_inventory_files":len(sources["sources"]), "archive_records":len(old["historical_archive"]["records"]),
                "prior_audits_and_generators_executed":False}

    def manuscript(self):
        old = (ROOT/OLD).read_text(); new = (ROOT/NEW).read_text()
        tests = {"title_verbatim":old.splitlines()[0] == new.splitlines()[0]}
        for label, first, last in [
          ("hypothesis", "The central hypothesis is as follows:", "\n\nThe paper makes"),
          ("four_contributions", "The paper makes four contributions:", "\nThe scope is"),
          ("terminology", "### Terminology contract", "### Claim boundaries"),
        ]:
            tests[label+"_verbatim"] = section(old, first, last).rstrip() == section(new, first, last).rstrip()
        old_claim = section(old, "### Claim boundaries", "## 1. Introduction").strip()
        new_claim = new.split("### Claim boundaries",1)[1]
        tests["claim_boundaries_verbatim"] = new_claim.startswith(old_claim[len("### Claim boundaries"):])
        old_body = section(old, "## 1. Introduction", "## Draft tables").strip()
        new_body = section(new, "## 1. Introduction", "## Declarations").strip()
        expected = old_body
        for before, after in PROSE_EDITS:
            self.check(expected.count(before) == 1, "Cross-reference edit target not unique: " + before[:80])
            expected = expected.replace(before, after, 1)
        tests["scientific_body_only_authorized_publication_edits"] = expected == new_body
        for name, result in tests.items(): self.check(result, "Manuscript preservation: " + name)
        results = []
        for n in range(1,10):
            pattern = rf"^### 5\.{n}\. .*?(?=^### 5\.\d+\. |^## |\Z)"
            a = re.search(pattern, old, re.M|re.S).group(0)
            b = re.search(pattern, new, re.M|re.S).group(0)
            same = numbers(a) == numbers(b)
            self.check(same, f"Results 5.{n} numerical tokens changed")
            results.append({"section":f"5.{n}", "numerical_tokens_unchanged":same, "numerical_tokens":numbers(b)})
        headings = ["## Abstract", "## Keywords", "## 1. Introduction", "## 2. Related Work", "## 3. Method / Proposed Framework",
                    "## 4. Experimental Setup", "## 5. Results", "## 6. Discussion", "## 7. Limitations", "## 8. Conclusion", "## Declarations", "## References"]
        for h in headings: self.check(new.count(h) == 1, "Missing/nonunique required heading: " + h)
        abstract = section(new, "## Abstract", "## Keywords").split("\n",1)[1].strip()
        words = len(abstract.split())
        self.check(180 <= words <= 280, f"Unexpected abstract length: {words}")
        abstract_terms = ["simulation-only", "task-specific", "deterministic", "97.333%", "24 fresh, success-conditioned",
                          "same 47 of 50", "not a clean task-success advantage or statistical equivalence",
                          "one frozen checkpoint", "29/30", "0/30", "lagging phase", "controller perception remained unchanged",
                          "failed its primary confirmatory criterion", "not establish broad task generalization"]
        for term in abstract_terms: self.check(term.lower() in abstract.lower(), "Abstract boundary missing: " + term)
        keywords = section(new,"## Keywords","## 1. Introduction").split("\n",1)[1].strip().rstrip(".").split("; ")
        self.check(5 <= len(keywords) <= 8, "Keyword count outside 5–8")
        limitations = section(new,"## 7. Limitations","## 8. Conclusion")
        topics = {"one task":r"one registered bimanual table-setting task", "simulation":r"simulation-only",
                  "no real robot":r"no real-robot experiment", "deterministic motor":r"Low-level motor execution is deterministic",
                  "task-specific gate":r"task-specific VLA gate", "bounded objects":r"primitive objects",
                  "success-conditioned data":r"success-conditioned", "four fixed trajectories":r"four represented",
                  "within-task fresh":r"within the same nominal task distribution", "one contrast checkpoint":r"one frozen VLA checkpoint",
                  "failed ACT comparator":r"failed ACT closed-loop comparator", "no clean benefit":r"No clean task-success improvement",
                  "no equivalence":r"equivalence or noninferiority", "bounded language":r"language|linguistic"}
        checks = {key:bool(re.search(pattern, limitations,re.I)) for key,pattern in topics.items()}
        for key,good in checks.items(): self.check(good, "Limitation topic absent: " + key)
        placeholders = re.findall(r"\[AUTHOR INPUT REQUIRED — [^\]]+\]",new)
        self.check(len(placeholders) == 9, "Expected exactly nine author/declaration input placeholders")
        self.check(len(re.findall(r"\[MANUAL FIGURE PLACEHOLDER",new)) == 2, "Expected exactly two intentional manual-diagram placeholders")
        for title in ["Authors and affiliations", "Corresponding author", "Funding", "Acknowledgments", "Conflict of interest",
                      "Data availability", "Code availability", "Ethics statement", "Author contributions"]:
            self.check(title in new, "Missing author/declaration category: " + title)
        for path in [NEW, INVENTORY]: self.source(path, "New author-review manuscript/inventory")
        return {"checks":tests, "scientific_body_diff":list(difflib.unified_diff(expected.splitlines(),new_body.splitlines(),lineterm="")) if expected!=new_body else [],
                "authorized_publication_edits":PROSE_EDITS, "results":results, "abstract_words":words,
                "abstract_qualification_checks":abstract_terms, "keywords":keywords, "limitation_topics":checks,
                "honest_author_input_placeholders":placeholders,
                "semantic_check_limit":"Exact preservation and keyword presence supplement a separate assistant scientific reading, not author approval."}

    def tables(self):
        inventory = finite_json(TABLES)
        self.check(inventory["base_commit"] == BASE, "Table base mismatch")
        self.check(inventory["tables_total"] == 9 and inventory["main_tables"] == 3 and inventory["supplementary_tables"] == 6, "Table disposition counts")
        self.expected(inventory["generator"], TABLES)
        self.check({Path(x["stem"]).name for x in inventory["tables"]} == set(TABLE_STEMS), "Unexpected table stems")
        reports = []
        for table in inventory["tables"]:
            for output in table["outputs"]: self.expected(output, TABLES)
            stem = table["stem"]
            data = finite_json(stem+".json"); manifest = finite_json(stem+".provenance.json")
            self.check(manifest["base_commit"] == BASE and manifest["new_experiments"] is False, "Table manifest scope: " + stem)
            self.expected(manifest["generator"], stem+".provenance.json")
            for record in manifest["sources"]:
                self.check(record["path"] in self.tree, "Table input not frozen: " + record["path"])
                self.expected(record, stem+".provenance.json")
                self.source(record["path"], stem, record.get("fields"),record.get("sample_units"),record.get("transformations"))
            text=(ROOT/(stem+".md")).read_text()
            self.check(table["caption"] in text and table["caption"] == data["caption"] == manifest["caption"], "Table caption mismatch: " + stem)
            if data["disposition"] == "main":
                embedded=text.replace("# ","### ",1)
                embedded=re.sub(r"\]\((table-[^)]+)\)",r"](tables/v0.4/\1)",embedded)
                self.check(embedded.strip() in (ROOT/NEW).read_text(), "Main table not embedded verbatim except heading/relative-link rebasing: " + stem)
            widths = [len(line.split("|"))-2 for line in text.splitlines() if line.startswith("|")]
            self.check(max(widths,default=0) <= table["layout"]["maximum_columns"], "Table declared width mismatch: " + stem)
            n = data["original_table_number"]
            full_match = None
            if data["disposition"] == "supplementary":
                original = finite_json(f"paper/tables/v0.2/table-{n}-{OLD_TABLES[n]}.json")
                full_match = data["numerical_data"] == original
                self.check(full_match, "Full supplementary numerical record changed: " + stem)
            if "table-s4-" in stem:
                for term in ["original image's controller-phase target", "WAIT class 0", "success", "not task success"]:
                    self.check(term in text, "S4 target/interpretation note missing: " + term)
            if "table-s5-" in stem:
                self.check("0†" in text and "early truncation" in text and "not a temporal decrease" in text, "S5 strong truncation/lag clarification missing")
            reports.append({"stem":stem,"disposition":data["disposition"],"maximum_columns":max(widths,default=0),"complete_original_numerical_record":full_match})
        return {"inventory":self.identity(TABLES),"tables":reports,"fit_scope":"Source reflow only; no PDF or physical table-width proof claimed."}

    def reference(self):
        manuscript = (ROOT/NEW).read_text()
        body = manuscript.split("## References",1)[0]
        bibliography = section(manuscript,"## References","## Final figure placements")
        canonical = (ROOT/"paper/references-v0.4.md").read_text()
        # The independent reference auditor supplies a ready-to-insert section.
        canonical = canonical[canonical.index("## References"):].strip() if "## References" in canonical else canonical.strip()
        self.check(bibliography.strip() == canonical, "Embedded bibliography differs from audited references-v0.4.md")
        ids = re.findall(r'<a id="(r\d+)"', bibliography)
        cited = re.findall(r"\]\(#(r\d+)\)",body)
        self.check(len(ids) == 24 and len(set(ids)) == 24, "Bibliography must contain R01–R24 once")
        self.check(set(ids) == set(cited), "Uncited or missing external references")
        self.check(len(cited) == 34, "External body citation count changed unexpectedly")
        for path in [REFERENCE,"paper/reference-audit-v0.4.md","paper/references-v0.4.md"]:
            self.source(path,"Independent primary-source bibliography audit")
        report = finite_json(REFERENCE)
        self.check(report["research_base"] == BASE, "Reference audit base mismatch")
        self.expected(report["source_manuscript"], REFERENCE)
        for output in report["outputs"].values(): self.expected(output, REFERENCE)
        return {"record":self.identity(REFERENCE), "external_entries":len(ids), "body_citation_links":len(cited),
                "uncited":sorted(set(ids)-set(cited)), "cited_but_missing":sorted(set(cited)-set(ids)),
                "embedded_reference_section_matches_audited_source":bibliography.strip()==canonical,
                "scope":"Checks the independent reference record and assembled anchors; does not repeat network retrieval or infer publication metadata."}

    def strong_sequences(self):
        rows = []
        for seed in range(9101,9131):
            path = f"artifacts/research/vla_closed_loop_contrast_episodes/seed_{seed}_vla_strong.json"
            self.source(path,"Lagging-not-temporal-regression claim",["result.decisions[*].{expected_phase,predicted_phase,latest_completed_phase,accepted,rejection_reason}"],"one matched environment, checkpoint 2026")
            d = finite_json(path)["result"]["decisions"]
            observed = {key:[r[key] for r in d] for key in ["expected_phase","predicted_phase","latest_completed_phase","accepted"]}
            self.check(observed == {"expected_phase":[1,2,3,4],"predicted_phase":[1,1,2,2],"latest_completed_phase":[None,1,2,3],"accepted":[True,True,True,False]}, f"Strong sequence changed: {seed}")
            self.check(d[-1]["rejection_reason"] == "illegal_phase", f"Unexpected rejection reason: {seed}")
            rows.append(dict(seed=seed, path=path, **observed))
        return {"matched_environments":30,"model_seed":2026,"temporal_prediction_decreases":0,"records":rows}

    def link_check(self):
        reports = []; external = 0; cache = {}; honest = []
        for path in sorted(self.expected_new):
            if not path.endswith(".md") or not (ROOT/path).exists(): continue
            text = (ROOT/path).read_text()
            leftovers = re.findall(r"\bTODO\b|\bTBD\b|\bFIXME\b|\[INSERT\b|\[[^\]\n]*(?:ASSEMBLY PENDING|SUMMARY PENDING)[^\]\n]*\]|<!--\s*V0\d+_[A-Z_]+\s*-->",text)
            self.check(not leftovers, f"Unresolved assembly markers in {path}: {leftovers}")
            honest.extend({"path":path,"text":x} for x in re.findall(r"\[(?:AUTHOR INPUT REQUIRED|MANUAL FIGURE PLACEHOLDER|MANUAL [^\]]*REQUIRED)[^\]]*\]",text))
            for destination in links(text):
                parsed = urlsplit(destination)
                if parsed.scheme or parsed.netloc: external += 1; continue
                target = ((ROOT/path).parent/unquote(parsed.path)).resolve() if parsed.path else ROOT/path
                try: relative = target.relative_to(ROOT).as_posix()
                except ValueError:
                    self.errors.append(f"Link leaves repository: {path}: {destination}"); continue
                exists = target.exists() or relative == AUDIT
                self.check(exists, f"Broken local link: {path}: {destination}")
                valid = None
                if target.suffix == ".md" and parsed.fragment and target.exists():
                    if relative not in cache: cache[relative] = anchors(target.read_text())
                    valid = unquote(parsed.fragment) in cache[relative]
                    self.check(valid, f"Broken Markdown anchor: {path}: {destination}")
                reports.append({"from":path,"destination":destination,"target":relative,"exists":exists,"anchor_valid":valid})
                if relative in self.tree and self.tree[relative]["kind"] == "blob":
                    self.source(relative,"Frozen manuscript/table/inventory citation")
        return {"local_occurrences":len(reports),"external_links_not_refetched":external,"links":reports,"intentional_metadata_and_manual_artwork_placeholders":honest}

    def repository(self):
        changed = []; blobs = []; submodules = []
        for path, entry in sorted(self.tree.items()):
            full = ROOT/path
            if entry["kind"] == "commit":
                rev = subprocess.check_output(["git","-C",str(full),"rev-parse","HEAD"],cwd=ROOT).decode().strip()
                self.check(rev == entry["oid"], "Submodule revision changed: " + path)
                submodules.append({"path":path,"base":entry["oid"],"current":rev}); continue
            try:
                b = os.readlink(full).encode() if entry["mode"] == "120000" else full.read_bytes()
                oid = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
                mode = entry["mode"] == "120000" or bool(full.stat().st_mode & stat.S_IXUSR) == (entry["mode"] == "100755")
                if oid != entry["oid"] or not mode: changed.append({"path":path,"bytes_match":oid==entry["oid"],"mode_matches":mode})
                blobs.append({"path":path,"git_blob":oid,"bytes":len(b)})
            except OSError as e: changed.append({"path":path,"error":str(e)})
        self.check(not changed, "Frozen tracked files changed: " + str(changed))
        visible = {p.decode() for p in git("ls-files","--others","--exclude-standard","-z").split(b"\0") if p}
        indexed = {p.decode() for p in git("ls-files","-z").split(b"\0") if p}
        new = ((visible | indexed) - set(self.tree)) - UNRELATED
        self.check((new | {AUDIT}) == self.expected_new, f"New-path allowlist mismatch: unexpected={sorted(new-self.expected_new)}, missing={sorted(self.expected_new-new-{AUDIT})}")
        self.check(not (indexed & UNRELATED), "Unrelated personal paths staged/indexed")
        self.check(not any(p.endswith(".pdf") for p in new), "This phase must not create PDFs")
        return {"base_entries":len(self.tree),"base_blobs_checked":len(blobs),"all_base_bytes_and_modes_unchanged":not changed,
                "changed_entries":changed,"submodules":submodules,"base_blob_inventory_sha256":sha(json.dumps(blobs,sort_keys=True,separators=(",",":")).encode()),
                "authorized_new_paths":sorted(self.expected_new),"unrelated_untracked_present_not_opened":sorted(visible&UNRELATED),
                "portability":"Allowlisted personal paths may be absent in a fresh clone. Ignored caches are excluded; unrelated personal contents are never opened."}

    def figures(self):
        manifest = finite_json(FIGURES); audit = finite_json(LAYOUT)
        self.check(manifest["frozen_research_head"] == BASE == audit["frozen_research_head"], "Figure base mismatch")
        self.check(manifest["new_experiments"] is False and manifest["pdf_generated"] is False, "Figure build scope")
        self.check({x["asset"] for x in manifest["plates"]} == set(FIGURE_STEMS), "Figure asset stem coverage")
        self.check(len(manifest["plates"]) == 15 and manifest["main_figures"] == 5 and manifest["supplementary_plates"] == 10, "Figure dispositions/counts")
        self.check(audit["assets"] == manifest["plates"], "Figure manifest and layout audit disagree")
        self.expected(audit["generator"], LAYOUT)
        for record in audit["sources"]:
            self.check(record["path"] in self.tree, "Figure layout input not frozen: " + record["path"])
            self.expected(record, LAYOUT)
        reports = []
        for plate in manifest["plates"]:
            name = plate["asset"]
            self.expected(plate["provenance"], FIGURES)
            provenance = finite_json(plate["provenance"]["path"])
            self.expected(provenance["generator"], plate["provenance"]["path"])
            for record in provenance["sources"]:
                self.check(record["path"] in self.tree, "Figure input not frozen: " + record["path"])
                self.expected(record, name)
                self.source(record["path"], name,record.get("fields"),record.get("sample_units"),record.get("transformations"))
            self.check(provenance["outputs"] == plate["outputs"], "Figure output map mismatch: " + name)
            self.check(provenance["caption"] == plate["caption"] and provenance["layout"] == plate["layout"], "Figure caption/layout mismatch: " + name)
            self.check(plate["caption"] in (ROOT/NEW).read_text(), "Manuscript does not retain exact final figure caption: " + name)
            self.check(provenance["new_experiments"] is False and provenance["old_generators_executed"] is False, "Figure provenance execution boundary: " + name)
            for path, digest in plate["outputs"].items(): self.expected({"path":path,"sha256":digest},name)
            svg_path = f"paper/figures/v0.4/{name}.svg"
            root = ET.fromstring((ROOT/svg_path).read_bytes())
            layout = plate["layout"]
            width_pt = float(root.attrib["width"].removesuffix("pt"))
            height_pt = float(root.attrib["height"].removesuffix("pt"))
            view = [float(x) for x in root.attrib["viewBox"].split()]
            width_mm = width_pt/72*25.4; height_mm = height_pt/72*25.4
            target = layout["intended_width_mm"]
            self.check(target in (90,180), "Unexpected insertion width: " + name)
            self.check(math.isclose(width_mm,target,abs_tol=1e-5) and height_mm <= 240, "Figure physical size invalid: " + name)
            # Independent font-size extraction; translations/pivot positions do
            # not affect the height-vector norm, so retain only each 2×2 part.
            def multiply(a,b):
                return ((a[0][0]*b[0][0]+a[0][1]*b[1][0],a[0][0]*b[0][1]+a[0][1]*b[1][1]),
                        (a[1][0]*b[0][0]+a[1][1]*b[1][0],a[1][0]*b[0][1]+a[1][1]*b[1][1]))
            identity=((1.,0.),(0.,1.))
            def transform(text):
                current=identity
                for op,args in re.findall(r"(matrix|translate|scale|rotate)\s*\(([^)]*)\)",text):
                    a=[float(x) for x in re.findall(r"[-+]?(?:\d*\.)?\d+(?:[eE][-+]?\d+)?",args)]
                    linear=identity
                    if op=="matrix":linear=((a[0],a[2]),(a[1],a[3]))
                    elif op=="scale":linear=((a[0],0.),(0.,a[1] if len(a)>1 else a[0]))
                    elif op=="rotate":
                        theta=math.radians(a[0]);c=math.cos(theta);s=math.sin(theta)
                        linear=((c,-s),(s,c))
                    current=multiply(current,linear)
                return current
            fonts=[]
            def walk(node, parent=identity, inherited=None):
                matrix=multiply(parent,transform(node.attrib.get("transform","")))
                style=node.attrib.get("style","")
                size=re.search(r"font-size:\s*([\d.]+)(?:px|pt)",style)
                if size is None:size=re.search(r"font:\s*(?:[^;]*?\s)?([\d.]+)(?:px|pt)(?:\s|/)",style)
                local=float(size.group(1)) if size else inherited
                if node.tag.rsplit("}",1)[-1] in {"text","tspan"} and node.text and node.text.strip():
                    self.check(local is not None, "Unmeasurable SVG text: " + name)
                    if local is not None:fonts.append(local*math.hypot(matrix[0][1],matrix[1][1])*target/25.4*72/view[2])
                for child in node:walk(child,matrix,local)
            walk(root)
            self.check(bool(fonts), "SVG contains no measurable text: " + name)
            for key,value in [("minimum_effective_font_pt",min(fonts)),("median_effective_font_pt",statistics.median(fonts)),("maximum_effective_font_pt",max(fonts))]:
                self.check(math.isclose(layout[key],value,abs_tol=1e-8), "Figure font measurement mismatch: " + name + " " + key)
            self.check(min(fonts)>=8-1e-6 and len(fonts)==layout["text_elements"], "Figure font size/count bound: " + name)
            self.check(math.isclose(layout["counterfactual_at_90mm_minimum_pt"],min(fonts)*90/target,abs_tol=1e-8), "Counterfactual 90-mm font mismatch: " + name)
            with Image.open(ROOT/f"paper/figures/v0.4/{name}.png") as image:
                dimensions=image.size;image.verify()
            self.check(abs(dimensions[0]-width_pt/72*240)<=1 and abs(dimensions[1]-height_pt/72*240)<=1, "PNG export dimensions mismatch: " + name)
            reports.append({"asset":name,"disposition":plate["disposition"],"width_mm":width_mm,"height_mm":height_mm,
                            "minimum_font_pt_independent_svg_check":min(fonts),"text_elements":len(fonts),"png_dimensions":dimensions})
        return {"manifest":self.identity(FIGURES),"layout_audit":self.identity(LAYOUT),"plates":reports,
                "real_frame_pixel_audit":self.frame_pixels(),
                "scope":"Independent SVG parse/physical-font arithmetic and PNG dimensions; no rerendering. Assistant visual findings are retained in the figure owner's audit, not human approval or a PDF proof."}

    def frame_pixels(self):
        report=[]
        for family, stem in [("F","figure-f-contrast-boundary"),("G","figure-g-task-montage")]:
            expected=[]
            if family=="F":
                for variant in ["vla_clean","vla_moderate","vla_strong"]:
                    path=f"artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/{variant}/manifest.json"
                    frame=finite_json(path)["frames"][3]
                    expected.append((frame["gate_path"],frame["gate_rgb_sha256"]))
            else:
                manifest=finite_json("artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json")
                expected=[(frame["path"],frame["high_quality_rgb_pixels_sha256"]) for frame in manifest["frames"]]
                self.check(len(expected)==8 and expected[0][1]==expected[1][1], "G first two image identities/count")
                self.check(manifest["frames"][0]["snapshot_qpos_sha256"]==manifest["frames"][1]["snapshot_qpos_sha256"], "G initial qpos mismatch")
            xml=ET.fromstring((ROOT/f"paper/figures/v0.4/{stem}.svg").read_bytes())
            embedded=[node for node in xml.iter() if node.tag.rsplit("}",1)[-1]=="image"]
            self.check(len(embedded)==len(expected),f"Wrong embedded image count in {stem}")
            for index,(node,(path,pixels)) in enumerate(zip(embedded,expected)):
                href=node.attrib.get("{http://www.w3.org/1999/xlink}href",node.attrib.get("href",""))
                self.check(href.startswith("data:image/png;base64,"),f"Non-PNG/external SVG image in {stem}")
                payload=base64.b64decode(href.split(",",1)[1])
                with Image.open(io.BytesIO(payload)) as image:
                    actual=sha(image.convert("RGB").tobytes());size=image.size
                with Image.open(ROOT/path) as source_image:
                    source_pixels=sha(source_image.convert("RGB").tobytes());source_size=source_image.size
                self.check(actual==source_pixels==pixels and size==source_size,f"Source/embedded scientific pixels differ: {stem} image{index}")
                report.append({"figure":family,"index":index,"source_path":path,"rgb_sha256":pixels,"embedded_rgb_sha256":actual,
                               "dimensions":size,"matches_source":actual==source_pixels==pixels and size==source_size})
        return {"embedded_scientific_images":len(report),"frames":report,"operations":"Read-only RGB hash comparison of embedded SVG PNG payloads against complete saved source frames; no image transformation."}

    def run(self):
        prior = self.prior(); manuscript = self.manuscript(); tables = self.tables(); figures = self.figures()
        reference = self.reference(); sequences = self.strong_sequences(); markdown = self.link_check(); repository = self.repository()
        package = [self.identity(path) for path in sorted(self.expected_new-{AUDIT})]
        for path in sorted(self.expected_new-{AUDIT}):
            if path.endswith(".json") and (ROOT/path).exists(): finite_json(path)
        report = {"schema":"mise.manuscript.audit.v0.4","base_commit":BASE,"status":"passed" if not self.errors else "failed",
                  "errors":self.errors,"warnings":self.warnings,"new_experiments":False,"new_pdf":False,
                  "validator":self.identity(SELF),"prior_publication_revalidation":prior,"manuscript":manuscript,
                  "tables":tables,"figures":figures,"references":reference,"strong_sequence_audit":sequences,
                  "markdown":markdown,"repository_integrity":repository,"hash_checks":self.hash_checks,
                  "source_hash_trace":[self.trace[p] for p in sorted(self.trace)],"new_package_files_excluding_audit":package,
                  "new_package_count_including_audit":len(self.expected_new),
                  "cycle_policy":"Own audit bytes excluded; no timestamp or mutable HEAD string. Repeated runs must be byte-identical after the package is frozen.",
                  "limits":["No simulator/model/training/experimental runner or prior publication generator is imported or executed.",
                            "This author-review source/preview audit is not a journal PDF, human approval, or real-robot validation.",
                            "Intentional author metadata and manual artwork placeholders remain explicit."]}
        assert AUDIT not in self.tree
        (ROOT/AUDIT).write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
        print(json.dumps({"status":report["status"],"errors":self.errors,"base_blobs":repository["base_blobs_checked"],
                          "hash_checks":len(self.hash_checks),"local_links":markdown["local_occurrences"],
                          "package_count":len(self.expected_new),"audit":self.identity(AUDIT)},indent=2))
        return 0 if not self.errors else 1


if __name__ == "__main__":
    raise SystemExit(Audit().run())
