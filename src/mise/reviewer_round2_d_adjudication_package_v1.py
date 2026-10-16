"""Build a private offline package for an independently blinded third human.

Inputs contain only the disputed public image rows, the unchanged rubric and
native PNG bytes. This module never reads a response store, private map, model,
physical truth or outcome. It does not create human decisions or a study freeze.
The caller must select the exact disputed opaque IDs before invoking it.
"""
from __future__ import annotations

import ctypes
from copy import deepcopy
import errno
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile

from . import annotation_ui_store as ui
from . import reviewer_round2_d_stage1_annotations_v2 as forms
from . import reviewer_round2_d_annotation_ingestion_v1 as ingestion
from .reviewer_round2_d_annotations import validate_public_package


SUBMISSION_SCHEMA = "mise.D.blinded-adjudication-submission.v1"
ADJUDICATION_SCHEMA = ingestion.ADJUDICATION_SCHEMA
ATTESTATION_FIELDS = ("genuine_third_human", "did_not_annotate_original_assignments",
                      "no_forbidden_materials_viewed")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _descriptor(raw):
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}


def validate_submission(envelope, package_sha256, expected_adjudicator_id,
                        expected_rater_ids, disagreement_ids):
    """Validate a returned human submission, without edits or freeze authority.

    The caller supplies the previously published manifest hash, confirmed third
    human identity, original two identities and exact independently established
    disputed-ID set. File reading, original-byte retention and the later study
    freeze remain separate. The returned annotation is a detached deep copy.
    """
    _require(isinstance(package_sha256, str) and len(package_sha256) == 64
             and all(char in "0123456789abcdef" for char in package_sha256),
             "The published adjudication manifest hash is required.")
    _require(isinstance(expected_rater_ids, dict) and set(expected_rater_ids) == {"A", "B"}
             and len({ingestion._identity(value) for value in expected_rater_ids.values()}) == 2,
             "The original two independently confirmed human identities are required.")
    _require(isinstance(disagreement_ids, (list, tuple, set, frozenset))
             and 1 <= len(disagreement_ids) <= 200
             and all(isinstance(value, str) and len(value) == 64
                     and all(char in "0123456789abcdef" for char in value)
                     for value in disagreement_ids)
             and len(set(disagreement_ids)) == len(disagreement_ids),
             "An exact nonempty set of disputed opaque IDs is required.")
    _require(isinstance(envelope, dict)
             and set(envelope) == {"schema", "package_sha256", "annotation", "attestations"},
             "The returned submission envelope contains missing or unexpected fields.")
    _require(envelope["schema"] == SUBMISSION_SCHEMA
             and envelope["package_sha256"] == package_sha256,
             "The returned submission does not bind this exact published package.")
    attestations = envelope["attestations"]
    _require(isinstance(attestations, dict) and set(attestations) == set(ATTESTATION_FIELDS)
             and all(attestations[field] is True for field in ATTESTATION_FIELDS),
             "All three explicit third-human and non-exposure attestations are required.")
    ingestion._validate_adjudication(envelope["annotation"], expected_adjudicator_id,
                                      expected_rater_ids, set(disagreement_ids))
    return deepcopy(envelope["annotation"])


def _safe_path(path):
    path = Path(os.path.abspath(os.fspath(path)))
    for part in reversed((path, *path.parents)):
        _require(not part.is_symlink(), "Package paths must not contain symlinks.")
    return path


def _write_new(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _same_inode(left, right):
    return (left.st_dev, left.st_ino) == (right.st_dev, right.st_ino)


def _copy_staged_files(source_fd, destination_fd):
    """Copy private staging through anchored descriptors, without replacing files."""
    for name in sorted(os.listdir(source_fd)):
        before = os.stat(name, dir_fd=source_fd, follow_symlinks=False)
        _require(before.st_uid == os.geteuid(), "Staging must belong to the current owner.")
        is_directory = stat.S_ISDIR(before.st_mode)
        _require(stat.S_IMODE(before.st_mode) == (0o700 if is_directory else 0o600)
                 and (is_directory or (stat.S_ISREG(before.st_mode) and before.st_nlink == 1)),
                 "Staging must contain only private ordinary files and directories.")
        source = os.open(name, os.O_RDONLY | os.O_NOFOLLOW
                         | (os.O_DIRECTORY if is_directory else 0), dir_fd=source_fd)
        try:
            _require(_same_inode(before, os.fstat(source)), "Staged input changed during publication.")
            if is_directory:
                os.mkdir(name, mode=0o700, dir_fd=destination_fd)
                target = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                 dir_fd=destination_fd)
            else:
                target = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                 0o600, dir_fd=destination_fd)
            try:
                os.fchmod(target, 0o700 if is_directory else 0o600)
                target_identity = os.fstat(target)
                if is_directory:
                    _copy_staged_files(source, target)
                else:
                    while chunk := os.read(source, 1024 * 1024):
                        remaining = memoryview(chunk)
                        while remaining:
                            written = os.write(target, remaining)
                            if written <= 0:
                                raise OSError(errno.EIO, "Private package copy did not advance.")
                            remaining = remaining[written:]
                    after = os.fstat(source)
                    _require((before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                             == (after.st_size, after.st_mtime_ns, after.st_ctime_ns),
                             "Staged input changed during publication.")
                    os.fsync(target)
                _require(_same_inode(target_identity, os.stat(
                    name, dir_fd=destination_fd, follow_symlinks=False)),
                    "Private package destination changed during publication.")
            finally:
                os.close(target)
        finally:
            os.close(source)
    os.fsync(destination_fd)


def _publish_copy_exclusive(staging, destination):
    """Nonatomic private fallback: reserve exclusively and retain incomplete output."""
    destination = Path(destination)
    parent_fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    source_fd = None
    target_fd = None
    reserved = False
    try:
        source_fd = os.open(staging, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        os.mkdir(destination.name, mode=0o700, dir_fd=parent_fd)
        reserved = True
        target_fd = os.open(destination.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=parent_fd)
        os.fchmod(target_fd, 0o700)
        target_identity = os.fstat(target_fd)
        os.fsync(parent_fd)
        _copy_staged_files(source_fd, target_fd)
        _require(_same_inode(target_identity, os.stat(
            destination.name, dir_fd=parent_fd, follow_symlinks=False)),
            "Private package directory changed during publication.")
        os.fsync(parent_fd)
    except Exception as error:
        if reserved:
            raise OSError(getattr(error, "errno", None) or errno.EIO,
                          "Private adjudication destination retained; publication failed or incomplete. "
                          "Do not distribute it or retry into the same destination.") from error
        raise
    finally:
        if target_fd is not None:
            os.close(target_fd)
        if source_fd is not None:
            os.close(source_fd)
        os.close(parent_fd)
    return {"mode": "EXCLUSIVE_COPY_NONATOMIC", "atomic": False}


def _publish_directory(staging, destination):
    """Prefer atomic no-clobber rename; unsupported filesystems use exclusive copy."""
    library = ctypes.CDLL(None, use_errno=True)
    rename = getattr(library, "renameat2", None)
    if rename is None:
        return _publish_copy_exclusive(staging, destination)
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(staging), -100, os.fsencode(destination), 1) != 0:
        code = ctypes.get_errno()
        if code in {errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP}:
            return _publish_copy_exclusive(staging, destination)
        raise OSError(code, "Adjudication package was not published: " + os.strerror(code))
    return {"mode": "ATOMIC_RENAME_NOREPLACE", "atomic": True}


_PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file: data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; form-action 'none'; base-uri 'none'; object-src 'none'">
<title>Independent blinded adjudication</title>
<style>
:root{font-family:system-ui,sans-serif;color:#172635;background:#eef2f5;line-height:1.5}
*{box-sizing:border-box}body{margin:0}main{max-width:1120px;margin:auto;padding:24px}
h1{font-size:1.8rem;line-height:1.2;margin:0 0 12px}h2{font-size:1.25rem;margin-top:0}
.card{background:white;border:1px solid #d4dde4;border-radius:12px;padding:22px;margin:18px 0}
.note{color:#465b6c}.grid{display:grid;grid-template-columns:minmax(280px,1fr) minmax(280px,1fr);gap:24px}
.image-box{display:flex;justify-content:center;align-items:center;min-height:280px;background:#14202b;border-radius:8px;overflow:hidden}
img{display:block;width:100%;max-width:512px;image-rendering:auto;object-fit:contain}
label{display:block;font-weight:600;margin:14px 0 5px}select,textarea,input[type=text]{width:100%;padding:10px;border:1px solid #7890a3;border-radius:6px;font:inherit;color:inherit;background:white}
textarea{min-height:140px;resize:vertical}.checks label{display:flex;gap:10px;align-items:flex-start;font-weight:400}
input[type=checkbox]{margin-top:6px;flex:none}.buttons{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0 4px}
button,.file-label{font:inherit;padding:10px 16px;border-radius:7px;border:1px solid #1c536c;background:#fff;color:#16445a;cursor:pointer}
button.primary{background:#145b76;color:white}button:disabled{opacity:.5;cursor:not-allowed}
button:focus-visible,input:focus-visible,textarea:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #d28b00;outline-offset:3px}
.file-label{display:inline-block;font-weight:400;margin:0}.visually-hidden{position:absolute;width:1px;height:1px;padding:0;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.status{min-height:1.5em;white-space:pre-wrap;overflow-wrap:anywhere}.error{color:#a52222}progress{width:100%;height:14px}
.opaque{font-family:monospace;font-size:.8rem;overflow-wrap:anywhere}summary{cursor:pointer;font-weight:600}
@media(max-width:720px){main{padding:12px}.card{padding:16px}.grid{grid-template-columns:1fr}.image-box{min-height:256px}}
</style></head><body><main>
<header><h1>Independent blinded adjudication</h1>
<p>Work independently as the third human researcher. Use only these images, boundary definitions and the supplied rubric. Do not consult either original annotator or their responses.</p>
<p class="note">This page works offline. Changes remain in this tab until you download a draft or completed submission. Keep downloaded files private.</p></header>
<section class="card"><details><summary>Read the unchanged rubric</summary>
<p id="rubric-instructions"></p><p>Uncertain and OBSERVABILITY_UNDETERMINED are valid judgments when evidence is insufficient. Do not guess.</p>
<ul id="boundary-definitions"></ul></details>
<div class="buttons"><button id="save-draft" type="button">Download draft</button>
<label class="file-label" for="load-draft">Load draft</label><input id="load-draft" class="visually-hidden" type="file" accept=".json,application/json"></div>
<p id="file-status" class="status" role="status" aria-live="polite"></p></section>
<section class="card" aria-labelledby="item-title"><h2 id="item-title"></h2>
<p id="progress-text" aria-live="polite"></p><progress id="progress" max="1" value="0"></progress>
<div class="grid"><div><div class="image-box"><img id="image" alt="Native RGB image for the current boundary" width="256" height="256"></div>
<p id="image-status" class="status" role="status"></p><p id="boundary"></p><p id="opaque" class="opaque"></p></div>
<div><label for="category">Observability category</label><select id="category"></select>
<label for="cue">Relevant visual cue</label><select id="cue"></select>
<label for="target_visibility">Target visibility</label><select id="target_visibility"></select>
<label for="rationale">Your rationale</label><textarea id="rationale" maxlength="4000" placeholder="Explain your judgment from this image and boundary definition."></textarea>
<p class="note">Describe the image evidence. Do not infer hidden contact history, forces or later outcomes.</p></div></div>
<div class="buttons"><button id="previous" type="button">Previous</button><button id="next" type="button">Next</button>
<button id="next-unanswered" type="button">Next unanswered</button></div></section>
<section class="card"><h2>Complete your submission</h2>
<p>Finish every assigned image, enter your genuine registered researcher ID, and confirm each statement yourself.</p>
<label for="rater-id">Your genuine researcher ID</label><input id="rater-id" type="text" maxlength="200" autocomplete="off" spellcheck="false">
<div class="checks">
<label><input id="independent-blinded" type="checkbox"><span>I made these judgments independently and blinded, using only the supplied images and rubric.</span></label>
<label><input id="genuine-third-human" type="checkbox"><span>I am the genuine third human researcher assigned to this adjudication.</span></label>
<label><input id="not-original-rater" type="checkbox"><span>I did not annotate either original assignment.</span></label>
<label><input id="no-forbidden-materials" type="checkbox"><span>I have not viewed the original responses, assignment or physical-truth information, model predictions, or future outcomes.</span></label>
</div><p id="finish-help" class="status"></p>
<button id="finish" class="primary" type="button" disabled>Download completed submission</button>
<p class="note">After completing and attesting, return the completed JSON privately to the project lead for unchanged validation and archiving. Neither original rater may revise it. Downloading it does not finalize the scientific freeze.</p>
<p id="finish-status" class="status" role="status" aria-live="polite"></p></section>
</main>
<script id="package-data" type="application/json">__PACKAGE_DATA__</script>
<script>
(() => {
  "use strict";
  const data = JSON.parse(document.getElementById("package-data").textContent);
  const $ = id => document.getElementById(id);
  const fields = ["category", "cue", "target_visibility"];
  const options = {category:data.rubric.categories, cue:data.rubric.cue, target_visibility:data.rubric.target_visibility};
  const attestationKeys = ["genuine_third_human", "did_not_annotate_original_assignments", "no_forbidden_materials_viewed"];
  const checks = ["independent-blinded", "genuine-third-human", "not-original-rater", "no-forbidden-materials"];
  const ids = new Set(data.package.records.map(row => row.opaque_id));
  let records = data.blank_records.map(row => ({...row}));
  let current = 0, dirty = false, imageReady = false, imageGeneration = 0;
  function validText(value) {
    if (typeof value !== "string") return false;
    for (const character of value) {
      const code = character.codePointAt(0);
      if (code >= 0xD800 && code <= 0xDFFF) return false;
    }
    return true;
  }
  function validId(value) {
    return validText(value) && value === value.trim() && value.length >= 1 && value.length <= 200 && !/[\u0000-\u001f]/.test(value);
  }
  function complete(row) {
    return fields.every(field => options[field].includes(row[field])) && validText(row.rationale) && row.rationale.trim().length > 0 && row.rationale.length <= 4000;
  }
  function commitCurrent() {
    for (const field of fields) records[current][field] = $(field).value || null;
    records[current].rationale = $("rationale").value;
  }
  function allChecked() { return checks.every(id => $(id).checked); }
  function updateProgress() {
    const count = records.filter(complete).length;
    $("progress-text").textContent = `${count} of ${records.length} images answered`;
    $("progress").max = records.length; $("progress").value = count;
    $("previous").disabled = current === 0;
    $("next").disabled = current === records.length - 1;
    $("finish").disabled = !imageReady || count !== records.length || !validId($("rater-id").value.trim()) || !allChecked();
    $("finish-help").textContent = count !== records.length ? `Answer the remaining ${records.length - count} image(s) before completing your submission.` : "All images are answered. Confirm your identity and all four statements to complete.";
  }
  function render() {
    const item = data.package.records[current], row = records[current];
    $("item-title").textContent = `Image ${current + 1} of ${records.length}`;
    $("boundary").textContent = item.boundary_definition;
    $("opaque").textContent = `Image ID: ${item.opaque_id}`;
    for (const field of fields) $(field).value = row[field] || "";
    $("rationale").value = row.rationale;
    imageReady = false;
    for (const field of [...fields, "rationale"]) $(field).disabled = true;
    const generation = ++imageGeneration;
    const image = $("image");
    $("image-status").className = "status";
    $("image-status").textContent = "Loading the supplied native image…";
    image.onload = () => {
      if (generation !== imageGeneration) return;
      if (image.naturalWidth !== 256 || image.naturalHeight !== 256) { image.onerror(); return; }
      imageReady = true;
      for (const field of [...fields, "rationale"]) $(field).disabled = false;
      $("image-status").textContent = "Native 256 × 256 RGB image";
      updateProgress();
    };
    image.onerror = () => {
      if (generation !== imageGeneration) return;
      imageReady = false;
      $("image-status").className = "status error";
      $("image-status").textContent = "This image could not be loaded. Keep the extracted images folder beside index.html and contact the project lead if it remains unavailable. Do not guess.";
      updateProgress();
    };
    image.src = item.native_RGB;
    updateProgress();
  }
  function changeItem(index) { commitCurrent(); current = index; render(); }
  for (const field of fields) {
    const blank = document.createElement("option"); blank.value = ""; blank.textContent = "Choose a response…"; $(field).appendChild(blank);
    for (const choice of options[field]) {
      const option = document.createElement("option"); option.value = choice; option.textContent = choice; $(field).appendChild(option);
    }
  }
  $("rubric-instructions").textContent = data.rubric.instructions;
  for (const definition of data.rubric.boundary_definitions) {
    const item = document.createElement("li"); item.textContent = definition; $("boundary-definitions").appendChild(item);
  }
  for (const field of [...fields, "rationale"]) $(field).addEventListener("input", () => { commitCurrent(); dirty = true; $("finish-status").textContent = ""; updateProgress(); });
  for (const id of ["rater-id", ...checks]) $(id).addEventListener("input", () => { dirty = true; $("finish-status").textContent = ""; updateProgress(); });
  $("previous").addEventListener("click", () => { if (current > 0) changeItem(current - 1); });
  $("next").addEventListener("click", () => { if (current < records.length - 1) changeItem(current + 1); });
  $("next-unanswered").addEventListener("click", () => {
    commitCurrent();
    for (let step = 1; step <= records.length; step++) {
      const index = (current + step) % records.length;
      if (!complete(records[index])) { current = index; render(); return; }
    }
    $("file-status").textContent = "All assigned images have a response.";
  });
  function envelope(isComplete) {
    const identity = $("rater-id").value.trim();
    return {schema:data.submission_schema, package_sha256:data.package_sha256,
      annotation:{schema:data.annotation_schema, annotation_status:isComplete ? "COMPLETED" : "DRAFT",
        rater_id:identity || null, rater_kind:"HUMAN", independent_blinded:isComplete,
        records:records.map(row => ({...row}))},
      attestations:{genuine_third_human:isComplete, did_not_annotate_original_assignments:isComplete, no_forbidden_materials_viewed:isComplete}};
  }
  function download(documentValue, prefix) {
    const file = new Blob([JSON.stringify(documentValue, null, 2) + "\n"], {type:"application/json"});
    const url = URL.createObjectURL(file), link = document.createElement("a");
    link.href = url; link.download = `${prefix}-${data.package_sha256.slice(0, 12)}.json`;
    document.body.appendChild(link); link.click(); link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    dirty = false;
  }
  $("save-draft").addEventListener("click", () => {
    commitCurrent();
    const identity = $("rater-id").value.trim();
    if (identity && !validId(identity)) { $("file-status").textContent = "Correct or clear the researcher ID before downloading a draft."; return; }
    download(envelope(false), "adjudication-draft");
    $("file-status").textContent = "Draft download requested. Confirm the JSON was saved before closing this tab. This draft is not a completed submission. Statements must be confirmed again after loading.";
  });
  function exactKeys(value, expected) {
    return value !== null && typeof value === "object" && !Array.isArray(value) && Object.keys(value).sort().join("|") === [...expected].sort().join("|");
  }
  function validateDraft(value) {
    if (!exactKeys(value, ["schema", "package_sha256", "annotation", "attestations"]) || value.schema !== data.submission_schema || value.package_sha256 !== data.package_sha256) throw new Error("This draft does not belong to this exact image package.");
    const annotation = value.annotation;
    if (!exactKeys(annotation, ["schema", "annotation_status", "rater_id", "rater_kind", "independent_blinded", "records"]) || annotation.schema !== data.annotation_schema || annotation.annotation_status !== "DRAFT" || annotation.rater_kind !== "HUMAN" || annotation.independent_blinded !== false || !(annotation.rater_id === null || validId(annotation.rater_id))) throw new Error("This is not a valid unfinished adjudication draft. Completed submissions cannot be reopened here.");
    if (!exactKeys(value.attestations, attestationKeys) || !attestationKeys.every(key => value.attestations[key] === false)) throw new Error("Draft attestations are invalid.");
    if (!Array.isArray(annotation.records) || annotation.records.length !== records.length) throw new Error("The draft must account for every assigned image.");
    const indexed = new Map();
    for (const row of annotation.records) {
      if (!exactKeys(row, ["opaque_id", ...fields, "rationale"]) || typeof row.opaque_id !== "string" || !ids.has(row.opaque_id) || indexed.has(row.opaque_id)) throw new Error("The draft contains an unexpected or duplicate image ID.");
      if (!fields.every(field => row[field] === null || options[field].includes(row[field])) || !validText(row.rationale) || row.rationale.length > 4000) throw new Error("The draft contains invalid response fields.");
      indexed.set(row.opaque_id, {...row});
    }
    return {records:data.package.records.map(row => indexed.get(row.opaque_id)), identity:annotation.rater_id || ""};
  }
  $("load-draft").addEventListener("change", async event => {
    const file = event.target.files[0]; event.target.value = "";
    if (!file) return;
    if (dirty && !window.confirm("Replace the work in this tab with the selected draft? Download your current draft first if needed.")) return;
    try {
      if (file.size > 16 * 1024 * 1024) throw new Error("This draft file is too large.");
      const restored = validateDraft(JSON.parse(await file.text()));
      records = restored.records; $("rater-id").value = restored.identity;
      for (const id of checks) $(id).checked = false;
      const first = records.findIndex(row => !complete(row)); current = first < 0 ? 0 : first;
      dirty = false; render();
      $("file-status").className = "status";
      $("file-status").textContent = "Matching draft loaded. Review your work and confirm the statements again before completing.";
    } catch (error) {
      $("file-status").className = "status error";
      $("file-status").textContent = error instanceof SyntaxError ? "The selected file is not valid JSON. Your current work was retained." : `${error.message} Your current work was retained.`;
    }
  });
  $("finish").addEventListener("click", () => {
    commitCurrent();
    if (!imageReady || !records.every(complete) || !validId($("rater-id").value.trim()) || !allChecked()) { updateProgress(); return; }
    if (!window.confirm("Download your completed independent human submission? After completing and attesting, return it privately to the project lead for unchanged validation and archiving. Neither original rater may revise it.")) return;
    download(envelope(true), "adjudication-completed");
    $("finish-status").textContent = "Completed submission download requested. Confirm the JSON was saved and return it privately to the project lead. No study freeze or analysis was performed.";
  });
  window.addEventListener("beforeunload", event => { if (dirty) { event.preventDefault(); event.returnValue = ""; } });
  render();
})();
</script></body></html>
'''


def _html(package, rubric, package_sha256):
    data = {"package_sha256": package_sha256, "package": package, "rubric": rubric,
            "blank_records": [{"opaque_id": row["opaque_id"], "category": None, "cue": None,
                               "target_visibility": None, "rationale": ""} for row in package["records"]],
            "submission_schema": SUBMISSION_SCHEMA, "annotation_schema": ADJUDICATION_SCHEMA}
    encoded = json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)
    encoded = encoded.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    return _PAGE.replace("__PACKAGE_DATA__", encoded).encode("utf-8")


def _readme(count, package_sha256):
    return (f"INDEPENDENT BLINDED ADJUDICATION — {count} DISPUTED IMAGES\n\n"
            "Give only this complete package to the independently confirmed third human.\n"
            "The third researcher must not be either original annotator. Do not discuss or\n"
            "share judgments with original annotators while adjudicating.\n\n"
            "1. Save/extract the complete package on the third researcher's own computer.\n"
            "2. Open index.html in a modern browser. No server or internet is required.\n"
            "   Keep manifest.json, rubric.json and the images directory together.\n"
            "3. Use only the supplied native image, boundary definition and frozen rubric.\n"
            "   Do not view original responses/rationales, source mappings, assignment or\n"
            "   physical-truth information, model predictions, or future outcomes.\n"
            "4. Start from the blank controls and make every judgment independently.\n"
            "   Uncertainty is a valid human judgment; do not guess to obtain readiness.\n"
            "5. Download draft creates a private JSON copy. Verify it was saved before\n"
            "   closing the tab. Use Load draft in this same package to continue. There\n"
            "   is no automatic saving. Drafts are not completed submissions.\n"
            "6. To finish, answer every image, enter your genuine registered researcher ID,\n"
            "   and personally check all independence, identity and non-exposure statements.\n"
            "7. After completing and attesting, return the completed JSON privately to the\n"
            "   project lead for unchanged validation and archiving. Neither original\n"
            "   rater may revise it. Do not place it in shared public storage.\n\n"
            "The lead must validate the returned package binding, confirmed third-human\n"
            "identity and attestations. Do not modify either original human response.\n"
            "For the lead: publication prefers an atomic no-replace rename. A filesystem\n"
            "without that support uses exclusive private directory creation and copying,\n"
            "which is not atomic. Distribute only after the complete publication report\n"
            "and every file hash have been verified. An interrupted or failed copy stays\n"
            "private and incomplete; do not distribute or overwrite that destination.\n"
            "Downloading a submission does not adjudicate by software, authorize inference,\n"
            "or finalize the scientific freeze. This package includes disputed IDs only;\n"
            "agreed unresolved judgments are not silently changed by this workflow.\n\n"
            f"Manifest SHA256 (package_sha256): {package_sha256}\n").encode("utf-8")


def build_package(output_dir, package, rubric, image_bytes):
    """Publish a new private offline package; no original answers are accepted.

    The caller supplies exactly the disputed public rows and corresponding PNG
    bytes. This function cannot infer which rows were disputed. All inputs are
    checked before staging. Existing destinations are never overwritten. Atomic
    no-replace rename is preferred; unsupported filesystems use an exclusively
    created private destination and nonatomic file copying. Only staging is
    removed on failure. Any destination already created is retained, including
    an incomplete copy or uncertain fsync, without claiming successful durable
    publication. The caller must verify the returned descriptors before handoff.
    """
    _require(isinstance(package, dict) and set(package) == {"schema", "records"}
             and isinstance(package["records"], list) and 1 <= len(package["records"]) <= 200,
             "Provide only a nonempty disputed public package of at most 200 images.")
    _require(all(isinstance(row, dict) for row in package["records"]),
             "Every disputed public record must be a mapping.")
    ids = validate_public_package(package)
    _require(rubric == forms.rubric_document()
             and forms.json_bytes(rubric) == forms.json_bytes(forms.rubric_document()),
             "The original frozen rubric is required without additions or edits.")
    _require(isinstance(image_bytes, dict) and set(image_bytes) == ids,
             "Native image bytes must cover exactly the disputed opaque IDs.")
    for raw in image_bytes.values():
        _require(type(raw) is bytes and len(raw) <= ui.MAX_PNG_BYTES,
                 "Supply bounded native PNG bytes, not paths or other data.")
        ui._check_png(raw)
    output = _safe_path(output_dir)
    _require(not output.exists(), "The package destination already exists; nothing was overwritten.")
    _require(output.parent.is_dir(), "The package destination parent must already exist.")
    manifest_raw, rubric_raw = forms.json_bytes(package), forms.json_bytes(rubric)
    package_sha256 = hashlib.sha256(manifest_raw).hexdigest()
    files = {"manifest.json": manifest_raw, "rubric.json": rubric_raw,
             "index.html": _html(package, rubric, package_sha256),
             "README.txt": _readme(len(ids), package_sha256)}
    files.update({f"images/{opaque}.png": image_bytes[opaque] for opaque in sorted(ids)})
    staging = Path(tempfile.mkdtemp(prefix=".adjudication-pending-", dir=output.parent))
    try:
        os.chmod(staging, 0o700)
        (staging / "images").mkdir(mode=0o700)
        os.chmod(staging / "images", 0o700)
        for name, raw in files.items():
            _write_new(staging / name, raw)
        _sync_directory(staging / "images")
        _sync_directory(staging)
        publication = _publish_directory(staging, output)
        if staging.exists():
            shutil.rmtree(staging)
        _sync_directory(output.parent)
    except BaseException:
        if staging.exists():
            shutil.rmtree(staging)
        raise
    return {"schema": "mise.D.blinded-adjudication-package.v1", "status": "PUBLISHED",
            "output_dir": str(output), "record_count": len(ids), "package_sha256": package_sha256,
            "publication": publication,
            "files": {name: _descriptor(raw) for name, raw in files.items()},
            "human_answers_supplied": False, "scientific_freeze_created": False,
            "inference_authorized": False}
