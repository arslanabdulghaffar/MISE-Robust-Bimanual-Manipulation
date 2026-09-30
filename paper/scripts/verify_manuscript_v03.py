"""Verify manuscript v0.3 using frozen records; never run research/generator code.

Only paper/manuscript-audit-v0.3.json is written. The v0.2 verifier is neither
imported nor executed: its saved audit and source inventory are read-only inputs.
Run from the repository: python3 -B paper/scripts/verify_manuscript_v03.py
"""
from __future__ import annotations

from collections import Counter
import difflib
import hashlib
import html
import json
import math
import os
from pathlib import Path
import re
import stat
import statistics
import subprocess

from markdown_it import MarkdownIt
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
BASE = "c0c3a549ca057b2cd59c7c45c06d099b201e2bc6"
SELF = "paper/scripts/verify_manuscript_v03.py"
AUDIT = "paper/manuscript-audit-v0.3.json"
OLD = "paper/mise-manuscript-v0.2.md"
NEW = "paper/mise-manuscript-v0.3.md"
REVIEW = "paper/manual-review-findings-v0.3.md"
READABILITY = "paper/figure-readability-v0.3.json"
READABILITY_SCRIPT = "paper/scripts/audit_figure_readability_v03.py"
INDEX = "paper/publication-index-v0.2.md"
PRIOR_AUDIT = "paper/publication-audit-v0.2.json"
PRIOR_SOURCES = "paper/publication-sources-v0.2.json"
EXPECTED_NEW = {SELF,AUDIT,NEW,REVIEW,READABILITY,READABILITY_SCRIPT}
UNRELATED = {"p3_llama_result.tar.gz", "scripts/benchmark_vla_openvino.py",
             "scripts/research_perception_ceiling.py", "src/mise/server.py.bak-final-gui",
             "update_final_gui.py", "web/src/App.tsx.bak-final-gui"}
GOVERNING = ["docs/research/paper-evidence-matrix.md", "docs/research/paper-claim-ledger.md",
             "docs/research/paper-statistical-audit.md"]
FIGURES = ["figure-a-recovery","figure-b-handoff","figure-c-vla-generalization",
           "figure-d-offline-ood","figure-e-clean-closed-loop","figure-f-contrast-boundary",
           "figure-g-task-montage"]
REQUIRED_LIMITATION_TOPICS = [
    {"topic":"One main task", "patterns":[r"one registered bimanual table-setting task"]},
    {"topic":"Simulation-only evaluation", "patterns":[r"simulation-only",r"no real-robot experiment"]},
    {"topic":"Deterministic low-level motor execution", "patterns":[r"Low-level motor execution is deterministic, not learned"]},
    {"topic":"Task-specific VLA gate", "patterns":[r"task-specific VLA gate",r"seven-class image/text classifier"]},
    {"topic":"Narrow scene and object diversity", "patterns":[r"primitive objects",r"colored fiducials",r"narrow and task-specific"]},
    {"topic":"Success-conditioned VLA data", "patterns":[r"success-conditioned",r"25 collection attempts yielded 24 represented trajectories"]},
    {"topic":"Failed ACT closed-loop comparator", "patterns":[r"failed ACT closed-loop comparator",r"same smoke environment"]},
    {"topic":"No demonstrated clean-success improvement from the learned gate", "patterns":[r"No clean task-success improvement from the learned gate was demonstrated"]},
    {"topic":"Phase-5 contrast uses one frozen checkpoint", "patterns":[r"Phase-5 closed-loop contrast result uses one frozen VLA checkpoint",r"30 matched environments"]},
]
AUTHORIZED_RESULT_EDITS = {
    5: (
        "On 3,360 visual interventions per model, broad-command accuracy was 96.411% and different-phase-image accuracy 3.244%, a 93.167-point mean drop.",
        "On 3,360 visual interventions per model, agreement with the original image's target phase label was 96.411% before replacement and 3.244% after substitution of a different-phase image, a 93.167-point mean drop. The target label was retained: the latter value is not accuracy against the replacement image's phase.",
    ),
    8: ("Moderate-to-clean had zero discordance", "Clean-to-moderate had zero discordance"),
}


def sha(content): return hashlib.sha256(content).hexdigest()


def git(*args): return subprocess.check_output(["git",*args],cwd=ROOT)


def parse_json(path):
    def bad(value): raise ValueError("Non-finite JSON constant: "+value)
    data=json.loads(path.read_text(),parse_constant=bad)
    def finite(value):
        if isinstance(value,float) and not math.isfinite(value): raise ValueError("Non-finite float")
        if isinstance(value,dict):
            for child in value.values(): finite(child)
        elif isinstance(value,list):
            for child in value: finite(child)
    finite(data)
    return data


def markdown_links(text):
    out=[]
    for token in MarkdownIt("commonmark").parse(text):
        for child in token.children or []:
            if child.type=="link_open":out.append(child.attrGet("href"))
            elif child.type=="image":out.append(child.attrGet("src"))
    return out


def markdown_anchors(text):
    out=set(re.findall(r"\b(?:id|name)\s*=\s*[\"']([^\"']+)[\"']",text))
    tokens=MarkdownIt("commonmark").parse(text);counts=Counter()
    for i,t in enumerate(tokens):
        if t.type!="heading_open":continue
        plain="".join(c.content for c in tokens[i+1].children or [] if c.type in {"text","code_inline","html_inline"})
        slug=re.sub(r"[^\w\- ]","",html.unescape(re.sub(r"<[^>]*>","",plain)).lower()).replace(" ","-")
        n=counts[slug];counts[slug]+=1;out.add(slug if n==0 else f"{slug}-{n}")
    return out


def section(text,heading,next_heading):
    return heading+text.split(heading,1)[1].split(next_heading,1)[0]


def numbered_result(text,number):
    match=re.search(rf"^### 5\.{number}\. .*?(?=^### 5\.\d+\. |^## |\Z)",text,re.M|re.S)
    if match is None:raise ValueError(f"Missing Results 5.{number}")
    return match.group(0)


def numeric_tokens(text):
    # Citation labels/targets are identifiers, not reported numerical outcomes.
    text=re.sub(r"\[[^\]]+\]\([^)]+\)","",text)
    return re.findall(r"(?<![A-Za-z])[-+−]?\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?",text)


class Audit:
    def __init__(self):
        self.errors=[];self.warnings=[];self.trace={};self.files={};self.hash_checks=[]
        for record in git("ls-tree","-r","-z",BASE).split(b"\0"):
            if not record:continue
            metadata,name=record.split(b"\t",1);mode,kind,oid=metadata.decode().split()
            self.files[name.decode()]={"mode":mode,"kind":kind,"object":oid}

    def check(self,condition,message):
        if not condition:self.errors.append(message)
        return bool(condition)

    def identity(self,path):
        full=ROOT/path
        if not self.check(full.is_file(),f"Missing file: {path}"):return None
        b=full.read_bytes();return {"path":path,"sha256":sha(b),"bytes":len(b)}

    def frozen(self,path):
        r=self.identity(path)
        if r is None:return None
        entry=self.files.get(path)
        if not self.check(entry is not None and entry["kind"]=="blob",f"Not in frozen base: {path}"):return r
        b=(ROOT/path).read_bytes();oid=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        self.check(oid==entry["object"],f"Frozen file changed: {path}")
        return {**r,"base_git_blob":entry["object"]}

    def source(self,path,use,fields=None):
        if path not in self.trace:
            identity=self.frozen(path) if path in self.files else self.identity(path)
            if identity is None:return
            self.trace[path]={**identity,"frozen":path in self.files,"uses":[]}
        usage={"use":use,"fields":fields or "Entire source/document identity"}
        if usage not in self.trace[path]["uses"]:self.trace[path]["uses"].append(usage)

    def expected_hash(self,r,origin,frozen=True):
        actual=self.frozen(r["path"]) if frozen else self.identity(r["path"])
        if actual is None:return
        valid=self.check(actual["sha256"]==r["sha256"],f"Hash mismatch from {origin}: {r['path']}")
        if "bytes" in r:valid=self.check(actual["bytes"]==r["bytes"],f"Length mismatch from {origin}: {r['path']}") and valid
        self.hash_checks.append({"origin":origin,"path":r["path"],"sha256":actual["sha256"],"valid":valid})

    def prior_package(self):
        d=parse_json(ROOT/PRIOR_AUDIT);sources=parse_json(ROOT/PRIOR_SOURCES)
        self.check(d["status"]=="passed" and not d["errors"],"Previous publication audit did not pass")
        self.expected_hash(d["source_index"],PRIOR_AUDIT)
        self.expected_hash(d["verifier"],PRIOR_AUDIT)
        groups=[("publication_package.files",d["publication_package"]["files"]),
                ("asset_manifests",d["asset_manifests"]),("declared_output_hash_checks",d["declared_output_hash_checks"]),
                ("generator_and_helper_checks",d["generator_and_helper_checks"]),
                ("historical_archive.records",d["historical_archive"]["records"])]
        for label,records in groups:
            for r in records:self.expected_hash(r,PRIOR_AUDIT+":"+label)
        self.check(len(sources["sources"])==sources["source_files"],"Prior source inventory count mismatch")
        for r in sources["sources"]:self.expected_hash(r,PRIOR_SOURCES+":sources")
        self.expected_hash(sources["verifier"],PRIOR_SOURCES)
        for p in [*GOVERNING,OLD,INDEX,"paper/drawio-specifications-v0.2.md",
                  "paper/drawio-specifications-v0.2.provenance.json",PRIOR_AUDIT,PRIOR_SOURCES]:
            self.source(p,"Frozen manuscript/evidence/publication governing record")
        for stem in FIGURES:
            for ext in ["svg","pdf","png"]:
                self.source(f"paper/figures/v0.2/{stem}.{ext}","Unchanged master publication figure")
        return {"audit":self.identity(PRIOR_AUDIT),"source_inventory":self.identity(PRIOR_SOURCES),
                "previous_status":d["status"],"asset_manifests":len(d["asset_manifests"]),
                "source_files_revalidated":len(sources["sources"]),"archive_records_revalidated":len(d["historical_archive"]["records"]),
                "verification_method":"Read and revalidate stored digests against working files and the new frozen base; the prior verifier/audit/generators were not executed or rewritten."}

    def manuscript(self):
        old=(ROOT/OLD).read_text();new=(ROOT/NEW).read_text()
        old_contract=section(old,"### Terminology contract","## 1. Introduction")
        new_contract=section(new,"### Terminology contract","## 1. Introduction")
        old_core=section(old,"## 1. Introduction","## 5. Results")
        new_core=section(new,"## 1. Introduction","## 5. Results")
        old_refs=section(old,"## References","## Internal source notes")
        new_refs=section(new,"## References","## Internal source notes")
        old_contrib=section(old,"The paper makes four contributions:","\nThe scope is")
        new_contrib=section(new,"The paper makes four contributions:","\nThe scope is")
        old_hyp=section(old,"The central hypothesis is as follows:","\n\nThe paper makes")
        new_hyp=section(new,"The central hypothesis is as follows:","\n\nThe paper makes")
        tests={"title_identical":old.splitlines()[0]==new.splitlines()[0],
               "terminology_and_claim_boundary_contract_verbatim":old_contract==new_contract,
               "sections_1_to_4_verbatim":old_core==new_core,
               "four_contributions_verbatim":old_contrib==new_contrib,"hypothesis_verbatim":old_hyp==new_hyp,
               "external_reference_section_verbatim":old_refs==new_refs,
               "discussion_present":"## 6. Discussion" in new,
               "limitations_present":"## 7. Limitations" in new,
               "conclusion_present":"## 8. Conclusion" in new,
               "no_abstract_heading":not re.search(r"^#{1,6}\s+(?:\d+[.]?\s+)?Abstract\b",new,re.M|re.I)}
        for key,value in tests.items():self.check(value,f"Manuscript preservation/structure: {key}")
        results=[]
        for n in range(1,10):
            a=numbered_result(old,n);b=numbered_result(new,n)
            equal=a.rstrip()==b.rstrip();numbers_equal=numeric_tokens(a)==numeric_tokens(b)
            expected=a
            if n in AUTHORIZED_RESULT_EDITS:
                before,after=AUTHORIZED_RESULT_EDITS[n]
                self.check(a.count(before)==1,f"Authorized Results 5.{n} edit target is not unique")
                expected=a.replace(before,after,1)
            prose_scope_matches=expected.rstrip()==b.rstrip()
            self.check(prose_scope_matches,f"Prose change exceeds authorized scope in Results 5.{n}")
            self.check(numbers_equal,f"Numerical tokens changed in Results 5.{n}")
            results.append({"subsection":f"5.{n}","verbatim_except_terminal_whitespace":equal,
                            "numeric_tokens_unchanged":numbers_equal,"numeric_tokens":numeric_tokens(b),
                            "exact_authorized_prose_scope_matches":prose_scope_matches,
                            "authorized_edit_scope":("Original-label agreement clarification" if n==5 else "Paired comparison direction wording" if n==8 else "None"),
                            "changed_lines":list(difflib.unified_diff(a.splitlines(),b.splitlines(),lineterm="")) if not equal else []})
        old_tables=section(old,"## Draft tables","## Figure placements")
        new_tables=section(new,"## Draft tables","## Figure placements")
        def numerical_rows(text):
            return [numeric_tokens(line) for line in text.splitlines()
                    if line.startswith("|") and re.search(r"\d",line) and not re.fullmatch(r"[| :\-]+",line)]
        table_numbers_match=numerical_rows(old_tables)==numerical_rows(new_tables)
        self.check(table_numbers_match,"Embedded table numerical rows changed")
        limitations=section(new,"## 7. Limitations","## 8. Conclusion")
        self.check(len(REQUIRED_LIMITATION_TOPICS)==9,"Verifier requires the explicit nine-topic limitation checklist")
        topic_checks=[]
        for topic in REQUIRED_LIMITATION_TOPICS:
            present=all(re.search(pattern,limitations,re.I|re.S) for pattern in topic["patterns"])
            self.check(present,"Required limitation topic missing: "+topic["topic"])
            topic_checks.append({"topic":topic["topic"],"present":present,"required_patterns":topic["patterns"]})
        return {"checks":tests,"frozen_sections_1_to_4_sha256":sha(old_core.encode()),
                "frozen_contract_sha256":sha(old_contract.encode()),"external_references_sha256":sha(old_refs.encode()),
                "results":results,"embedded_table_numerical_rows_unchanged":table_numbers_match,
                "limitation_topics":topic_checks,"topic_check_limit":"Keyword presence supplements, not replaces, the separate scientific reading of the new prose."}

    def strong_sequences(self):
        rows=[]
        for seed in range(9101,9131):
            path=f"artifacts/research/vla_closed_loop_contrast_episodes/seed_{seed}_vla_strong.json"
            self.source(path,"Lagging phase estimate versus temporal/physical regression claim",[
                "result.decisions[*].{expected_phase,predicted_phase,latest_completed_phase,accepted,rejection_reason}",
                "result.{success,failure_category,gate_rejection}"])
            d=parse_json(ROOT/path);decisions=d["result"]["decisions"]
            expected=[r["expected_phase"] for r in decisions];predicted=[r["predicted_phase"] for r in decisions]
            latest=[r["latest_completed_phase"] for r in decisions]
            accepted=[r["accepted"] for r in decisions]
            self.check(expected==[1,2,3,4] and predicted==[1,1,2,2],f"Unexpected strong sequence at seed {seed}")
            self.check(latest==[None,1,2,3] and accepted==[True,True,True,False],f"Unexpected progress/authorization sequence at seed {seed}")
            self.check(decisions[-1]["rejection_reason"]=="illegal_phase",f"Unexpected rejection type at seed {seed}")
            rows.append({"seed":seed,"path":path,"sha256":self.trace[path]["sha256"],"expected_phases":expected,
                         "predicted_phases":predicted,"latest_completed_phases":latest,"accepted":accepted,
                         "any_temporal_prediction_decrease":any(b<a for a,b in zip(predicted,predicted[1:])),
                         "rejection_reason":decisions[-1]["rejection_reason"]})
        return {"matched_environments":30,"checkpoint_training_seed":2026,"contrast_factor":.25,
                "records":rows,"all_predictions_1_1_2_2":all(r["predicted_phases"]==[1,1,2,2] for r in rows),
                "temporal_prediction_decreases":sum(r["any_temporal_prediction_decrease"] for r in rows),
                "interpretation":"At the fourth boundary, predicted phase2 is behind completed phase3 and incompatible with eligible phase4. The prediction repeats its previous value2; it does not temporally decrease. This classification/authorization record is not evidence that the physical robot regressed."}

    def readability(self):
        d=parse_json(ROOT/READABILITY)
        self.check(d.get("schema_version",d.get("schema"))=="mise.publication.figure-readability.v0.3","Readability schema mismatch")
        self.check(d.get("publication_base_commit")==BASE,"Readability base mismatch")
        self.check(d.get("new_experiments") is False and d.get("existing_artwork_modified") is False,
                   "Readability record must declare no new experiments or artwork modifications")
        self.expected_hash(d["publication_index"],READABILITY)
        self.expected_hash(d["generator"],READABILITY,frozen=False)
        self.source(READABILITY,"New source measurements and assistant visual-review findings; not modified master assets")
        self.source(READABILITY_SCRIPT,"New publication-only readability inspection implementation")
        figures=d["figures"]
        self.check(len(figures)==7 and {f["stem"] for f in figures}==set(FIGURES),
                   "Readability review must include each of the seven programmatic figures exactly once")
        for name in ["C","D"]:
            record=d["selected_plot_range_checks"][name]
            self.expected_hash(record["source"],READABILITY+":selected_plot_range_checks."+name)
            self.source(record["source"]["path"],"Readability selected numerical plot-range audit",[
                v["exact_selector"] for k,v in record.items() if k!="source"])
        measures=[]
        for figure in figures:
            for src in figure["sources"]:self.expected_hash(src,READABILITY+":figures.sources")
            self.expected_hash(figure["original_generator"],READABILITY+":original_generator")
            values=[r["em_height_points_at_source"] for r in figure["text_runs"]]
            for name,value in [("minimum_pt",min(values)),("median_text_run_pt",statistics.median(values))]:
                self.check(math.isclose(figure["source_text"][name],value,abs_tol=1e-8),
                           f"Readability source text summary mismatch: {figure['stem']} {name}")
            self.check([s["requested_width_mm"] for s in figure["scenarios"]]==[90.,180.],
                       f"Readability widths differ from provisional scenarios: {figure['stem']}")
            for scenario in figure["scenarios"]:
                scale=min(scenario["requested_width_mm"]/figure["canvas"]["width_mm"],
                          d["working_assumptions"]["provisional_maximum_artwork_height_mm"]/figure["canvas"]["height_mm"])
                self.check(math.isclose(scale,scenario["uniform_scale"],abs_tol=1e-10),
                           f"Readability proportional scale mismatch: {figure['stem']}")
                for name,value in [("minimum_pt",min(values)*scale),("median_text_run_pt",statistics.median(values)*scale)]:
                    self.check(math.isclose(scenario["text"][name],value,abs_tol=1e-8),
                               f"Readability scaled text mismatch: {figure['stem']} {name}")
            measures.append({"figure":figure["figure"],"stem":figure["stem"],"source_text":figure["source_text"],
                             "scenarios":figure["scenarios"]})
        return {"record":self.identity(READABILITY),"generator":self.identity(READABILITY_SCRIPT),
                "figures_checked":len(figures),"source_and_generator_hashes_revalidated":True,
                "working_assumptions":d["working_assumptions"],"review_measures":measures,
                "selected_plot_range_checks":d["selected_plot_range_checks"],
                "measure_validation":"Source minimum/median recomputed from recorded transformed text runs; proportional 90/180-mm scale and final minimum/median recomputed arithmetically. SVG transform extraction itself is the readability script's separately hashed responsibility.",
                "scope":"Reads existing readability record only. Temporary proof image basenames/hashes are retained there as review metadata, not required repository source files. No figure is regenerated or resized by this verifier."}

    def links(self):
        checked=[];external=0;anchor_cache={}
        for relative in [NEW,REVIEW]:
            text=(ROOT/relative).read_text()
            leftovers=re.findall(r"<!--\s*V0[23]_[A-Z_]+\s*-->|\bTODO\b|\bTBD\b|\bFIXME\b|\[INSERT\b|\{\{[^}]+\}\}",text)
            self.check(not leftovers,f"Unfinished draft markers in {relative}: {leftovers}")
            for destination in markdown_links(text):
                parsed=urlsplit(destination)
                if parsed.scheme or parsed.netloc:external+=1;continue
                target=((ROOT/relative).parent/unquote(parsed.path)).resolve() if parsed.path else ROOT/relative
                try:path=target.relative_to(ROOT).as_posix()
                except ValueError:self.errors.append(f"Local link leaves repository: {relative}: {destination}");continue
                exists=target.exists() or path==AUDIT
                self.check(exists,f"Broken local link: {relative}: {destination}")
                valid=None
                if parsed.fragment and target.suffix==".md" and target.exists():
                    if path not in anchor_cache:anchor_cache[path]=markdown_anchors(target.read_text())
                    valid=unquote(parsed.fragment) in anchor_cache[path]
                    self.check(valid,f"Broken local Markdown anchor: {relative}: {destination}")
                checked.append({"from":relative,"destination":destination,"target":path,"exists":exists,"anchor_valid":valid})
                if path in self.files:self.source(path,"Frozen local citation used by v0.3 manuscript/review")
        return {"checked_occurrences":len(checked),"external_links_not_fetched":external,"links":checked,
                "scope":"New manuscript and manual review Markdown; frozen external reference list is compared verbatim, not refetched."}

    def repository(self):
        blobs=[];changed=[];submodules=[]
        for path,entry in sorted(self.files.items()):
            full=ROOT/path
            if entry["kind"]=="commit":
                current=subprocess.check_output(["git","-C",str(full),"rev-parse","HEAD"],cwd=ROOT).decode().strip()
                self.check(current==entry["object"],f"Submodule revision changed: {path}")
                submodules.append({"path":path,"base_commit":entry["object"],"current_commit":current});continue
            try:
                b=os.readlink(full).encode() if entry["mode"]=="120000" else full.read_bytes()
                oid=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
                mode_ok=True
                if entry["mode"] in {"100644","100755"}:mode_ok=bool(full.stat().st_mode&stat.S_IXUSR)==(entry["mode"]=="100755")
                if oid!=entry["object"] or not mode_ok:changed.append({"path":path,"bytes_match":oid==entry["object"],"mode_matches":mode_ok})
                blobs.append({"path":path,"git_blob":oid,"bytes":len(b)})
            except OSError as exc:changed.append({"path":path,"error":str(exc)})
        self.check(not changed,f"Frozen tracked files changed: {changed}")
        visible={p.decode() for p in git("ls-files","--others","--exclude-standard","-z").split(b"\0") if p}
        indexed={p.decode() for p in git("ls-files","-z").split(b"\0") if p}
        new=((visible|indexed)-set(self.files))-UNRELATED
        self.check((new|{AUDIT})==EXPECTED_NEW,f"New-file allowlist mismatch: missing={sorted(EXPECTED_NEW-new-{AUDIT})}, unexpected={sorted(new-EXPECTED_NEW)}")
        self.check(not (indexed&UNRELATED),"Unrelated personal files must not be indexed/staged")
        return {"base_entries":len(self.files),"base_blobs_checked":len(blobs),"base_blob_bytes":sum(r["bytes"] for r in blobs),
                "all_base_blob_bytes_and_modes_unchanged":not changed,"changed_entries":changed,"submodules":submodules,
                "base_blob_inventory_sha256":sha(json.dumps(blobs,sort_keys=True,separators=(",",":")).encode()),
                "authorized_new_paths":sorted(EXPECTED_NEW),"unrelated_untracked_present_not_opened":sorted(visible&UNRELATED),
                "portability":"Allowlisted personal paths may be absent in a fresh clone; present paths are never read and must remain untracked. Ignored caches are outside the Git-visible publication inventory."}

    def run(self):
        prior=self.prior_package();manuscript=self.manuscript();sequences=self.strong_sequences()
        readability=self.readability();links=self.links();repository=self.repository()
        self.source(REVIEW,"New independent scientific and presentation review record")
        self.source(NEW,"New manuscript reviewed against frozen contract and Results")
        package=[self.identity(p) for p in sorted(EXPECTED_NEW-{AUDIT})]
        report={"schema":"mise.manuscript.audit.v0.3","version":"0.3","frozen_base":BASE,
                "status":"passed" if not self.errors else "failed","errors":self.errors,"warnings":self.warnings,
                "new_experiments":False,"validator":self.identity(SELF),"prior_publication_revalidation":prior,
                "manuscript_contract":manuscript,"strong_contrast_sequence_audit":sequences,
                "readability_record_validation":readability,"markdown_links":links,"repository_integrity":repository,
                "hash_checks":self.hash_checks,"source_hash_trace":[self.trace[k] for k in sorted(self.trace)],
                "new_package_files_excluding_audit":package,"new_package_count_including_audit":len(EXPECTED_NEW),
                "cycle_policy":"Audit excludes its own bytes. New manuscript/review/readability records and both scripts are hashed; none depends on this audit's digest. No timestamps or mutable HEAD/status strings enter this report.",
                "limits":["Integrity checks and saved-record extraction only; no simulator, policy/model execution, training, research runner, or publication generator is imported or run.",
                          "Presence checks for limitation topics require the separate assistant scientific review; they do not certify prose semantics or imply human approval.",
                          "Existing v0.2 numerical/figure assets and audits are immutable inputs, not rewritten or retroactively improved.",
                          "Temporary readability proof files remain outside the repository; their review metadata is covered by the readability record hash."]}
        if AUDIT in self.files:raise ValueError("Refusing to overwrite a frozen audit")
        (ROOT/AUDIT).write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
        print(json.dumps({"status":report["status"],"errors":self.errors,"warnings":self.warnings,
                          "base_blobs":repository["base_blobs_checked"],"source_trace_files":len(self.trace),
                          "hash_checks":len(self.hash_checks),"local_links":links["checked_occurrences"],
                          "package_count":len(EXPECTED_NEW),"audit":self.identity(AUDIT)},indent=2))
        return 0 if not self.errors else 1


if __name__=="__main__":raise SystemExit(Audit().run())
