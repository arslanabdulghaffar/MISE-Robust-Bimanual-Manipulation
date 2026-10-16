"""Synthetic offline-package tests; never read real annotation or image inputs."""
from copy import deepcopy
import errno
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise import reviewer_round2_d_adjudication_package_v1 as builder
from mise import reviewer_round2_d_stage1_annotations_v2 as forms
from annotation_ui_fixtures import complete_row, synthetic_png


NODE = shutil.which("node") or next((str(path) for path in
    (Path.home() / ".vscode-server" / "bin").glob("*/node")
    if path.is_file() and os.access(path, os.X_OK)), None)

# Run only generated JavaScript over a synthetic DOM and in-memory downloads.
# Images trigger synthetic 256x256 load events; no browser, network, image file,
# scientific workspace, annotation service, or actual researcher is involved.
NODE_HARNESS = r'''
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const data = input.data, elements = new Map(), downloads = [], blobs = new Map();
let blobNumber = 0;
const state = {confirm:true};
class Element {
  constructor(tag, attrs={}) {
    this.tagName = tag; this.id = attrs.id || ""; this.listeners = new Map();
    this.value = attrs.value || ""; this.checked = "checked" in attrs;
    this.disabled = "disabled" in attrs; this.textContent = "";
    this.className = attrs.class || ""; this.children = [];
    this.naturalWidth = 256; this.naturalHeight = 256;
  }
  appendChild(child) { this.children.push(child); return child; }
  addEventListener(type, listener) {
    if (!this.listeners.has(type)) this.listeners.set(type, []);
    this.listeners.get(type).push(listener);
  }
  click() {
    if (this.tagName === "a") {
      assert.ok(blobs.has(this.href), "Download must use a generated Blob URL");
      downloads.push({filename:this.download, document:JSON.parse(blobs.get(this.href).raw)});
    }
  }
  remove() {}
  set src(value) { this._src = value; if (this.onload) this.onload(); }
  get src() { return this._src; }
}
for (const [tag, attrs] of input.elements) {
  if (attrs.id) elements.set(attrs.id, new Element(tag, attrs));
}
elements.get("package-data").textContent = JSON.stringify(data);
const document = {
  getElementById(id) { assert.ok(elements.has(id), "Unknown element " + id); return elements.get(id); },
  createElement(tag) { return new Element(tag); }, body:new Element("body")
};
const window = {
  listeners:new Map(), confirm() { return state.confirm; },
  setTimeout(fn) { fn(); return 1; },
  addEventListener(type, fn) { this.listeners.set(type, fn); }
};
const checks = ["independent-blinded", "genuine-third-human", "not-original-rater", "no-forbidden-materials"];
const $ = id => document.getElementById(id);
async function fire(id, type, extra={}) {
  const target = $(id), event = {target,...extra};
  for (const listener of target.listeners.get(type) || []) await listener(event);
}
async function value(id, next) { $(id).value = next; await fire(id, "input"); }
async function check(id, next) { $(id).checked = next; await fire(id, "input"); }
async function saveDraft() {
  const count = downloads.length;
  await fire("save-draft", "click");
  assert.equal(downloads.length, count + 1, "A valid draft must download");
  return downloads.at(-1).document;
}
async function loadDraft(draft, size) {
  const raw = typeof draft === "string" ? draft : JSON.stringify(draft);
  const target = {value:"SYNTHETIC selected file", files:[{
    size:size === undefined ? Buffer.byteLength(raw) : size,
    async text() { return raw; }
  }]};
  await fire("load-draft", "change", {target});
  assert.equal(target.value, "", "File chooser must be reset after a load attempt");
}
async function answerCurrent(rationale="SYNTHETIC SOFTWARE FIXTURE; not a human judgment.") {
  await value("category", "OBSERVABILITY_UNDETERMINED");
  await value("cue", "uncertain");
  await value("target_visibility", "uncertain");
  await value("rationale", rationale);
}
async function answerAll() {
  for (let index = 0; index < data.package.records.length; index++) {
    await answerCurrent("SYNTHETIC SOFTWARE FIXTURE " + index);
    if (index + 1 < data.package.records.length) await fire("next", "click");
  }
}
const context = vm.createContext({
  document, window, assert, data, state, downloads, checks, $, fire, value, check,
  saveDraft, loadDraft, answerCurrent, answerAll,
  Blob:class { constructor(parts) { this.raw = parts.join(""); } },
  URL:{ createObjectURL(blob) { const key = "blob:SYNTHETIC-" + (++blobNumber); blobs.set(key, blob); return key; },
        revokeObjectURL(key) { blobs.delete(key); } }
});
(async () => {
  for (const source of input.scripts) vm.runInContext(source, context, {timeout:2000});
  await vm.runInContext("(async () => {" + input.scenario + "\n})()", context, {timeout:5000});
  process.stdout.write("SYNTHETIC OFFLINE JS PASS\n");
})().catch(error => { process.stderr.write(error.stack + "\n"); process.exitCode = 1; });
'''


def png_chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def image_with_shape(width=256, height=256, color_type=2):
    channels = {0: 1, 2: 3, 6: 4}[color_type]
    scanlines = (b"\x00" + b"\x45" * width * channels) * height
    return (b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8,
                                             color_type, 0, 0, 0))
            + png_chunk(b"IDAT", zlib.compress(scanlines))
            + png_chunk(b"IEND", b""))


def synthetic_inputs(count=3):
    ids = [hashlib.sha256(f"SYNTHETIC-ADJUDICATION-{index}".encode()).hexdigest()
           for index in range(count)]
    package = {
        "schema": "mise.D.blind.annotation.package.v1",
        "records": [{"opaque_id": opaque, "native_RGB": f"images/{opaque}.png",
                     "boundary_definition": forms.frozen.BOUNDARY_DEFINITIONS[
                         3 if index % 2 == 0 else 5]}
                    for index, opaque in enumerate(ids)],
    }
    return package, forms.rubric_document(), {
        opaque: synthetic_png(index) for index, opaque in enumerate(ids)}


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.elements = []
        self.scripts = []
        self.active_script = None
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if tag == "script":
            self.active_script = {"attrs": attrs, "source": ""}

    def handle_data(self, data):
        if self.active_script is not None:
            self.active_script["source"] += data

    def handle_endtag(self, tag):
        if tag == "script" and self.active_script is not None:
            self.scripts.append(self.active_script)
            self.active_script = None


class PackageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="mise-SYNTHETIC-adjudication-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.output = self.root / "new-offline-package"
        self.package, self.rubric, self.images = synthetic_inputs()

    def build(self, **overrides):
        return builder.build_package(
            overrides.get("output_dir", self.output),
            overrides.get("package", self.package),
            overrides.get("rubric", self.rubric),
            overrides.get("image_bytes", self.images))

    def reject(self, **overrides):
        with self.assertRaises((ValueError, PermissionError)):
            self.build(**overrides)
        self.assertFalse(os.path.lexists(self.output))
        self.assertEqual(list(self.root.iterdir()), [])

    def run_page_scenario(self, scenario):
        self.build()
        page = Page((self.output / "index.html").read_text())
        embedded = next(script for script in page.scripts
                        if script["attrs"].get("id") == "package-data")
        payload = {"data": json.loads(embedded["source"]), "elements": page.elements,
                   "scripts": [script["source"] for script in page.scripts
                               if script["attrs"].get("type") != "application/json"],
                   "scenario": scenario}
        result = subprocess.run([NODE, "-e", NODE_HARNESS], input=json.dumps(payload),
                                text=True, capture_output=True, timeout=20, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "SYNTHETIC OFFLINE JS PASS\n")

    def test_publishes_exact_whitelist_and_canonical_frozen_documents(self):
        result = self.build()
        expected = {"manifest.json", "rubric.json", "index.html", "README.txt"}
        expected.update(f"images/{opaque}.png" for opaque in self.images)
        actual = {str(path.relative_to(self.output)) for path in self.output.rglob("*")
                  if path.is_file()}
        self.assertEqual(actual, expected)
        self.assertEqual((self.output / "manifest.json").read_bytes(),
                         forms.json_bytes(self.package))
        self.assertEqual((self.output / "rubric.json").read_bytes(),
                         forms.json_bytes(forms.rubric_document()))
        self.assertEqual(result["package_sha256"],
                         hashlib.sha256(forms.json_bytes(self.package)).hexdigest())

    def test_native_png_bytes_preserved_and_inputs_not_mutated(self):
        original = deepcopy((self.package, self.rubric, self.images))
        self.build()
        self.assertEqual(original, (self.package, self.rubric, self.images))
        for opaque, raw in self.images.items():
            self.assertEqual((self.output / "images" / f"{opaque}.png").read_bytes(), raw)

    def test_returned_descriptors_match_only_published_files(self):
        result = self.build()
        published = {str(path.relative_to(self.output)): path.read_bytes()
                     for path in self.output.rglob("*") if path.is_file()}
        self.assertEqual(set(result["files"]), set(published))
        self.assertEqual(result["record_count"], len(self.package["records"]))
        for relative, raw in published.items():
            self.assertEqual(result["files"][relative], {
                "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
        for name in ("records", "original_annotations", "rater_id", "private_map",
                     "annotation", "answers", "responses"):
            self.assertNotIn(name, result)

    def test_embedded_package_data_contains_only_blind_inputs_and_blank_answers(self):
        self.build()
        page = Page((self.output / "index.html").read_text())
        embedded = [script for script in page.scripts
                    if script["attrs"].get("id") == "package-data"]
        self.assertEqual(len(embedded), 1)
        self.assertEqual(embedded[0]["attrs"].get("type"), "application/json")
        data = json.loads(embedded[0]["source"])
        self.assertEqual(set(data), {"package_sha256", "package", "rubric",
                                     "blank_records", "submission_schema", "annotation_schema"})
        self.assertEqual(data["package"], self.package)
        self.assertEqual(data["rubric"], forms.rubric_document())
        self.assertEqual(data["package_sha256"], forms.digest(forms.json_bytes(self.package)))
        self.assertEqual(data["submission_schema"], "mise.D.blinded-adjudication-submission.v1")
        self.assertEqual(data["annotation_schema"], "mise.D.blind-disagreement-adjudication.v1")
        self.assertEqual(data["blank_records"], [
            {"opaque_id": row["opaque_id"], "category": None, "cue": None,
             "target_visibility": None, "rationale": ""}
            for row in self.package["records"]])

    def test_output_files_and_directories_are_owner_only_even_with_open_umask(self):
        previous = os.umask(0)
        try:
            self.build()
        finally:
            os.umask(previous)
        for path in (self.output, *self.output.rglob("*")):
            information = path.lstat()
            self.assertFalse(stat.S_ISLNK(information.st_mode))
            self.assertEqual(information.st_uid, os.getuid())
            self.assertEqual(stat.S_IMODE(information.st_mode),
                             0o700 if path.is_dir() else 0o600)
            if path.is_file():
                self.assertEqual(information.st_nlink, 1)

    def test_existing_directory_is_not_overwritten_or_extended(self):
        self.output.mkdir()
        sentinel = self.output / "existing.txt"
        sentinel.write_bytes(b"SYNTHETIC PRESERVE ME")
        before = sentinel.read_bytes()
        with self.assertRaises((FileExistsError, ValueError, PermissionError)):
            self.build()
        self.assertEqual(list(self.output.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_bytes(), before)

    def test_existing_regular_file_is_not_overwritten(self):
        self.output.write_bytes(b"SYNTHETIC ORIGINAL")
        with self.assertRaises((FileExistsError, ValueError, PermissionError)):
            self.build()
        self.assertEqual(self.output.read_bytes(), b"SYNTHETIC ORIGINAL")

    def test_existing_dangling_symlink_is_not_followed(self):
        target = self.root / "missing-target"
        self.output.symlink_to(target, target_is_directory=True)
        with self.assertRaises((FileExistsError, ValueError, PermissionError)):
            self.build()
        self.assertTrue(self.output.is_symlink())
        self.assertFalse(target.exists())

    def test_same_inputs_cannot_republish_destination(self):
        self.build()
        before = {path: path.read_bytes() for path in self.output.rglob("*")
                  if path.is_file()}
        with self.assertRaises((FileExistsError, ValueError, PermissionError)):
            self.build()
        self.assertEqual(before, {path: path.read_bytes() for path in before})

    def test_failed_publication_removes_staging_and_never_claims_output(self):
        with patch.object(builder, "_publish_directory",
                          side_effect=OSError("SYNTHETIC publication failure")):
            with self.assertRaises(OSError):
                self.build()
        self.assertFalse(os.path.lexists(self.output))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_destination_created_during_publication_is_not_overwritten(self):
        publish = builder._publish_directory

        def competing_publisher(staging, destination):
            destination = Path(destination)
            destination.mkdir(mode=0o700)
            (destination / "existing.txt").write_bytes(b"SYNTHETIC RACE WINNER")
            return publish(staging, destination)

        with patch.object(builder, "_publish_directory", side_effect=competing_publisher):
            with self.assertRaises((FileExistsError, ValueError, PermissionError)):
                self.build()
        self.assertEqual(list(self.root.iterdir()), [self.output])
        self.assertEqual([path.name for path in self.output.iterdir()], ["existing.txt"])
        self.assertEqual((self.output / "existing.txt").read_bytes(), b"SYNTHETIC RACE WINNER")

    def test_empty_or_overlarge_disputed_subset_rejected(self):
        for count in (0, 201):
            with self.subTest(count=count):
                package, rubric, images = synthetic_inputs(count)
                self.reject(package=package, rubric=rubric, image_bytes=images)

    def test_one_item_and_full_200_item_subset_are_supported(self):
        for count in (1, 200):
            with self.subTest(count=count):
                package, rubric, images = synthetic_inputs(count)
                destination = self.root / f"subset-{count}"
                result = self.build(output_dir=destination, package=package,
                                    rubric=rubric, image_bytes=images)
                self.assertEqual(result["package_sha256"],
                                 forms.digest(forms.json_bytes(package)))
                self.assertEqual(len(list((destination / "images").iterdir())), count)

    def test_forbidden_top_level_and_record_information_rejected(self):
        for name in ("original_annotations", "category", "rater_id", "source_seed",
                     "assignment", "outcome", "model_prediction", "private_map"):
            with self.subTest(field=name, level="package"):
                package = deepcopy(self.package)
                package[name] = "SYNTHETIC FORBIDDEN"
                self.reject(package=package)
            with self.subTest(field=name, level="record"):
                package = deepcopy(self.package)
                package["records"][0][name] = "SYNTHETIC FORBIDDEN"
                self.reject(package=package)

    def test_package_schema_missing_fields_and_malformed_records_rejected(self):
        mutations = (
            lambda value: value.__setitem__("schema", "unexpected.schema"),
            lambda value: value.pop("schema"),
            lambda value: value.pop("records"),
            lambda value: value.__setitem__("records", {}),
            lambda value: value["records"][0].pop("boundary_definition"),
            lambda value: value["records"].__setitem__(0, None),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                package = deepcopy(self.package)
                mutation(package)
                self.reject(package=package)

    def test_non_document_inputs_fail_validation_before_publication(self):
        for value in (None, [], "SYNTHETIC NOT A DOCUMENT"):
            for argument in ("package", "rubric", "image_bytes"):
                with self.subTest(argument=argument, value=value):
                    self.reject(**{argument: value})

    def test_semantic_uppercase_short_or_duplicate_opaque_ids_rejected(self):
        for opaque in ("human-A-image", "A" * 64, "a" * 63, "g" * 64):
            with self.subTest(opaque=opaque):
                package = deepcopy(self.package)
                package["records"][0]["opaque_id"] = opaque
                package["records"][0]["native_RGB"] = f"images/{opaque}.png"
                self.reject(package=package)
        package = deepcopy(self.package)
        package["records"][1] = deepcopy(package["records"][0])
        self.reject(package=package)

    def test_changed_boundary_or_escaping_image_filename_rejected(self):
        values = ("../private.png", "/tmp/private.png", "images/renamed.png",
                  "https://example.invalid/image.png")
        for value in values:
            with self.subTest(path=value):
                package = deepcopy(self.package)
                package["records"][0]["native_RGB"] = value
                self.reject(package=package)
        package = deepcopy(self.package)
        package["records"][0]["boundary_definition"] += " Modified."
        self.reject(package=package)

    def test_changed_rubric_or_added_rubric_metadata_rejected(self):
        for mutation in (
            lambda value: value.__setitem__("instructions", "Changed instructions"),
            lambda value: value["categories"].reverse(),
            lambda value: value.__setitem__("original_answers", []),
            lambda value: value.pop("boundary_definitions"),
        ):
            with self.subTest(mutation=mutation):
                rubric = deepcopy(self.rubric)
                mutation(rubric)
                self.reject(rubric=rubric)

    def test_missing_and_extra_native_images_rejected(self):
        images = dict(self.images)
        images.pop(next(iter(images)))
        self.reject(image_bytes=images)
        images = dict(self.images)
        images["f" * 64] = synthetic_png(101)
        self.reject(image_bytes=images)

    def test_native_png_size_mode_truncation_and_trailing_data_rejected(self):
        valid = next(iter(self.images.values()))
        invalid = (b"not a PNG", valid[:-1], valid + b"SYNTHETIC TRAILING DATA",
                   image_with_shape(width=255), image_with_shape(height=257),
                   image_with_shape(color_type=0), image_with_shape(color_type=6))
        for raw in invalid:
            with self.subTest(size=len(raw), prefix=raw[:8]):
                images = dict(self.images)
                images[next(iter(images))] = raw
                self.reject(image_bytes=images)

    def test_image_values_must_be_native_bytes(self):
        for value in (None, "SYNTHETIC NOT BYTES", [1, 2, 3]):
            with self.subTest(value=value):
                images = dict(self.images)
                images[next(iter(images))] = value
                self.reject(image_bytes=images)

    def test_png_metadata_chunks_cannot_disclose_provenance(self):
        valid = next(iter(self.images.values()))
        for kind in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"vpAg"):
            with self.subTest(kind=kind):
                images = dict(self.images)
                images[next(iter(images))] = (valid[:33]
                    + png_chunk(kind, b"SYNTHETIC SECRET PROVENANCE") + valid[33:])
                self.reject(image_bytes=images)

    def test_offline_page_has_no_remote_resources_storage_or_network_calls(self):
        self.build()
        page = Page((self.output / "index.html").read_text())
        for tag, attrs in page.elements:
            for attribute in ("src", "href", "action", "formaction"):
                target = attrs.get(attribute, "")
                self.assertFalse(re.match(r"(?i)(?:https?:)?//", target),
                                 f"Remote {tag} {attribute}")
            self.assertFalse(any(attribute.lower().startswith("on") for attribute in attrs),
                             "Inline event attributes unnecessarily enlarge the execution surface")
        script = "\n".join(item["source"] for item in page.scripts
                           if item["attrs"].get("type") != "application/json")
        for forbidden in (r"\bfetch\s*\(", r"\bXMLHttpRequest\b", r"\bWebSocket\b",
                          r"\bEventSource\b", r"\bsendBeacon\s*\(",
                          r"\blocalStorage\b", r"\bsessionStorage\b", r"\bindexedDB\b"):
            self.assertNotRegex(script, forbidden)
        self.assertIn(forms.digest(forms.json_bytes(self.package)),
                      (self.output / "index.html").read_text())

    @unittest.skipUnless(NODE, "An installed Node.js runtime is needed for the synthetic offline UI test")
    def test_javascript_starts_blank_and_downloads_unattested_draft(self):
        self.run_page_scenario(r'''
for (const id of ["category", "cue", "target_visibility", "rationale", "rater-id"]) assert.equal($(id).value, "");
for (const id of checks) assert.equal($(id).checked, false);
assert.equal($("finish").disabled, true);
await fire("finish", "click");
assert.equal(downloads.length, 0);
const draft = await saveDraft();
assert.equal(draft.schema, "mise.D.blinded-adjudication-submission.v1");
assert.equal(draft.package_sha256, data.package_sha256);
assert.equal(draft.annotation.schema, "mise.D.blind-disagreement-adjudication.v1");
assert.equal(draft.annotation.annotation_status, "DRAFT");
assert.equal(draft.annotation.rater_id, null);
assert.equal(draft.annotation.rater_kind, "HUMAN");
assert.equal(draft.annotation.independent_blinded, false);
assert.ok(Object.values(draft.attestations).every(value => value === false));
assert.deepEqual(draft.annotation.records, data.blank_records);
assert.match(downloads.at(-1).filename, /^adjudication-draft-[a-f0-9]{12}\.json$/);
''')

    @unittest.skipUnless(NODE, "An installed Node.js runtime is needed for the synthetic offline UI test")
    def test_javascript_requires_all_answers_identity_and_all_four_checks(self):
        self.run_page_scenario(r'''
await answerCurrent();
await value("rater-id", "SYNTHETIC-NOT-A-HUMAN-THIRD");
for (const id of checks) await check(id, true);
assert.equal($("finish").disabled, true, "An incomplete assignment cannot finish");
await fire("finish", "click");
assert.equal(downloads.length, 0);
await answerAll();
await value("rater-id", "");
assert.equal($("finish").disabled, true, "Identity is required");
await fire("finish", "click");
assert.equal(downloads.length, 0);
for (const identity of ["   ", "x".repeat(201), "SYNTHETIC\u0001ID", "\ud800"]) {
  await value("rater-id", identity);
  assert.equal($("finish").disabled, true, "Invalid identity cannot finish");
  await fire("finish", "click");
  assert.equal(downloads.length, 0);
}
await value("rater-id", "SYNTHETIC-NOT-A-HUMAN-THIRD");
for (const id of checks) {
  await check(id, false);
  assert.equal($("finish").disabled, true, "Each of the four statements is required");
  await fire("finish", "click");
  assert.equal(downloads.length, 0);
  await check(id, true);
}
assert.equal($("finish").disabled, false);
$("image").onerror();
assert.equal($("finish").disabled, true, "A failed current image blocks completion");
await fire("finish", "click");
assert.equal(downloads.length, 0);
''')

    @unittest.skipUnless(NODE, "An installed Node.js runtime is needed for the synthetic offline UI test")
    def test_javascript_final_envelope_and_confirmation_gate(self):
        self.run_page_scenario(r'''
await answerAll();
await value("rater-id", "SYNTHETIC-NOT-A-HUMAN-THIRD");
for (const id of checks) await check(id, true);
assert.equal($("finish").disabled, false);
state.confirm = false;
await fire("finish", "click");
assert.equal(downloads.length, 0, "Canceled confirmation cannot download completion");
state.confirm = true;
await fire("finish", "click");
assert.equal(downloads.length, 1);
const envelope = downloads[0].document;
assert.equal(Object.keys(envelope).sort().join(","), "annotation,attestations,package_sha256,schema");
assert.equal(envelope.schema, data.submission_schema);
assert.equal(envelope.package_sha256, data.package_sha256);
const annotation = envelope.annotation;
assert.equal(Object.keys(annotation).sort().join(","), "annotation_status,independent_blinded,rater_id,rater_kind,records,schema");
assert.equal(annotation.schema, data.annotation_schema);
assert.equal(annotation.annotation_status, "COMPLETED");
assert.equal(annotation.rater_id, "SYNTHETIC-NOT-A-HUMAN-THIRD");
assert.equal(annotation.rater_kind, "HUMAN");
assert.equal(annotation.independent_blinded, true);
assert.equal(annotation.records.length, data.package.records.length);
for (let index = 0; index < annotation.records.length; index++) {
  const row = annotation.records[index];
  assert.equal(Object.keys(row).sort().join(","), "category,cue,opaque_id,rationale,target_visibility");
  assert.equal(row.opaque_id, data.package.records[index].opaque_id);
  assert.equal(row.category, "OBSERVABILITY_UNDETERMINED");
  assert.equal(row.cue, "uncertain");
  assert.equal(row.target_visibility, "uncertain");
  assert.equal(row.rationale, "SYNTHETIC SOFTWARE FIXTURE " + index);
}
assert.equal(Object.keys(envelope.attestations).sort().join(","), "did_not_annotate_original_assignments,genuine_third_human,no_forbidden_materials_viewed");
assert.ok(Object.values(envelope.attestations).every(value => value === true));
assert.match(downloads[0].filename, /^adjudication-completed-[a-f0-9]{12}\.json$/);
''')

    @unittest.skipUnless(NODE, "An installed Node.js runtime is needed for the synthetic offline UI test")
    def test_javascript_invalid_drafts_preserve_current_work(self):
        self.run_page_scenario(r'''
await answerCurrent("SYNTHETIC EXISTING WORK TO PRESERVE");
const original = await saveDraft();
const mutations = [
  doc => { doc.package_sha256 = "f".repeat(64); },
  doc => { doc.annotation.records[1] = {...doc.annotation.records[0]}; },
  doc => { doc.annotation.records[0].opaque_id = "f".repeat(64); },
  doc => { doc.annotation.records.pop(); },
  doc => { doc.annotation.annotation_status = "COMPLETED"; },
  doc => { doc.annotation.independent_blinded = true; },
  doc => { doc.attestations.genuine_third_human = true; },
  doc => { doc.annotation.records[0].category = "INVALID RESPONSE"; },
  doc => { doc.annotation.records[0].source_seed = 123; },
  doc => { doc.annotation.records[0].rationale = "x".repeat(4001); },
  doc => { doc.annotation.records[0].rationale = "\ud800"; },
  doc => { doc.original_answers = []; }
];
for (const mutate of mutations) {
  const corrupted = JSON.parse(JSON.stringify(original)); mutate(corrupted);
  await loadDraft(corrupted);
  assert.match($("file-status").textContent, /retained/);
  assert.equal($("file-status").className, "status error");
  assert.deepEqual(await saveDraft(), original);
}
await loadDraft("{not JSON");
assert.match($("file-status").textContent, /not valid JSON/);
assert.deepEqual(await saveDraft(), original);
await loadDraft(original, 16 * 1024 * 1024 + 1);
assert.match($("file-status").textContent, /too large/);
assert.deepEqual(await saveDraft(), original);
''')

    @unittest.skipUnless(NODE, "An installed Node.js runtime is needed for the synthetic offline UI test")
    def test_javascript_matching_draft_restores_by_id_and_resets_attestations(self):
        self.run_page_scenario(r'''
await answerAll();
await value("rater-id", "SYNTHETIC-NOT-A-HUMAN-THIRD");
const draft = await saveDraft();
draft.annotation.records.reverse();
for (const id of checks) await check(id, true);
assert.equal($("finish").disabled, false);
await loadDraft(draft);
assert.match($("file-status").textContent, /^Matching draft loaded/);
for (const id of checks) assert.equal($(id).checked, false);
assert.equal($("finish").disabled, true);
assert.equal($("rater-id").value, "SYNTHETIC-NOT-A-HUMAN-THIRD");
assert.equal($("rationale").value, "SYNTHETIC SOFTWARE FIXTURE 0");
assert.equal($("image").src, data.package.records[0].native_RGB);
await fire("next", "click");
assert.equal($("rationale").value, "SYNTHETIC SOFTWARE FIXTURE 1");
assert.equal($("image").src, data.package.records[1].native_RGB);
const restored = await saveDraft();
assert.deepEqual(restored.annotation.records.map(row => row.opaque_id),
                 data.package.records.map(row => row.opaque_id));
assert.ok(Object.values(restored.attestations).every(value => value === false));
assert.equal(restored.annotation.independent_blinded, false);
''')

    @unittest.skipUnless(NODE, "An installed Node.js runtime is needed for the synthetic offline UI test")
    def test_javascript_navigation_preserves_answers_without_defaulting_unanswered(self):
        self.run_page_scenario(r'''
await answerCurrent("SYNTHETIC FIRST RESPONSE");
await fire("next-unanswered", "click");
assert.equal($("item-title").textContent, "Image 2 of 3");
for (const id of ["category", "cue", "target_visibility", "rationale"]) assert.equal($(id).value, "");
await fire("previous", "click");
assert.equal($("rationale").value, "SYNTHETIC FIRST RESPONSE");
assert.equal($("category").value, "OBSERVABILITY_UNDETERMINED");
assert.equal($("cue").value, "uncertain");
await fire("next", "click");
const draft = await saveDraft();
assert.equal(draft.annotation.records[0].rationale, "SYNTHETIC FIRST RESPONSE");
for (const row of draft.annotation.records.slice(1)) {
  assert.equal(row.category, null); assert.equal(row.cue, null);
  assert.equal(row.target_visibility, null); assert.equal(row.rationale, "");
}
''')


class PublicationFallbackTests(unittest.TestCase):
    """Unsupported filesystems and copy failures use only disposable fixtures."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="mise-SYNTHETIC-copy-publication-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.output = self.root / "new-offline-package"
        self.package, self.rubric, self.images = synthetic_inputs()

    def build(self, output=None):
        return builder.build_package(output or self.output, self.package, self.rubric, self.images)

    def rename_library(self, code=None, before_error=None):
        def rename(source_dir, source, destination_dir, destination, flags):
            self.assertEqual((source_dir, destination_dir, flags), (-100, -100, 1))
            if before_error is not None:
                before_error(Path(os.fsdecode(destination)))
            if code is None:
                os.rename(os.fsdecode(source), os.fsdecode(destination))
                return 0
            builder.ctypes.set_errno(code)
            return -1
        return SimpleNamespace(renameat2=rename)

    def assert_no_staging(self):
        self.assertEqual(list(self.root.glob(".adjudication-pending-*")), [])

    def assert_complete_private_copy(self, output, result):
        self.assertEqual(result["publication"], {
            "mode": "EXCLUSIVE_COPY_NONATOMIC", "atomic": False})
        files = {str(path.relative_to(output)): path.read_bytes()
                 for path in output.rglob("*") if path.is_file()}
        self.assertEqual(set(files), set(result["files"]))
        self.assertEqual(files["manifest.json"], forms.json_bytes(self.package))
        self.assertEqual(files["rubric.json"], forms.json_bytes(self.rubric))
        for relative, raw in files.items():
            self.assertEqual(result["files"][relative], {
                "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
        for opaque, raw in self.images.items():
            self.assertEqual(files[f"images/{opaque}.png"], raw)
        for path in (output, *output.rglob("*")):
            information = path.lstat()
            self.assertFalse(stat.S_ISLNK(information.st_mode))
            self.assertEqual(information.st_uid, os.getuid())
            self.assertEqual(stat.S_IMODE(information.st_mode),
                             0o700 if path.is_dir() else 0o600)
            if path.is_file():
                self.assertEqual(information.st_nlink, 1)
        self.assert_no_staging()

    def test_successful_rename_reports_atomic_publication(self):
        with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library()):
            result = self.build()
        self.assertEqual(result["publication"], {
            "mode": "ATOMIC_RENAME_NOREPLACE", "atomic": True})
        self.assert_no_staging()

    def test_missing_rename_symbol_uses_complete_private_copy(self):
        with patch.object(builder.ctypes, "CDLL", return_value=SimpleNamespace()):
            result = self.build()
        self.assert_complete_private_copy(self.output, result)

    def test_only_supported_unavailable_rename_errors_enable_fallback(self):
        for code in (errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP):
            with self.subTest(errno=code):
                output = self.root / f"fallback-{code}"
                with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library(code)):
                    result = self.build(output)
                self.assert_complete_private_copy(output, result)

    def test_ordinary_rename_errors_do_not_fallback(self):
        for code in (errno.EACCES, errno.EPERM, errno.EIO, errno.ENOSPC,
                     errno.EXDEV, errno.EEXIST):
            with self.subTest(errno=code):
                with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library(code)), \
                     patch.object(builder, "_copy_staged_files",
                                  side_effect=AssertionError("Unexpected fallback")):
                    with self.assertRaises(OSError) as raised:
                        self.build()
                self.assertEqual(raised.exception.errno, code)
                self.assertFalse(os.path.lexists(self.output))
                self.assertEqual(list(self.root.iterdir()), [])

    def test_copy_private_permissions_hold_even_with_open_umask(self):
        previous = os.umask(0)
        try:
            with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library(errno.EINVAL)):
                result = self.build()
        finally:
            os.umask(previous)
        self.assert_complete_private_copy(self.output, result)

    def test_copy_fallback_never_overwrites_racing_file_directory_or_symlink(self):
        for kind in ("file", "empty-directory", "directory", "symlink", "dangling-symlink"):
            with self.subTest(kind=kind):
                output = self.root / ("race-" + kind)
                target = self.root / ("target-" + kind)

                def create_destination(destination):
                    if kind == "file":
                        destination.write_bytes(b"SYNTHETIC RACE WINNER")
                    elif kind in {"empty-directory", "directory"}:
                        destination.mkdir(mode=0o700)
                        if kind == "directory":
                            (destination / "existing.txt").write_bytes(b"SYNTHETIC RACE WINNER")
                    else:
                        if kind == "symlink":
                            target.mkdir(mode=0o700)
                            (target / "existing.txt").write_bytes(b"SYNTHETIC RACE WINNER")
                        destination.symlink_to(target, target_is_directory=True)

                with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library(
                        errno.EINVAL, before_error=create_destination)):
                    with self.assertRaises((FileExistsError, ValueError, PermissionError)):
                        self.build(output)
                if kind == "file":
                    self.assertEqual(output.read_bytes(), b"SYNTHETIC RACE WINNER")
                elif kind == "empty-directory":
                    self.assertEqual(list(output.iterdir()), [])
                elif kind == "directory":
                    self.assertEqual([path.name for path in output.iterdir()], ["existing.txt"])
                    self.assertEqual((output / "existing.txt").read_bytes(), b"SYNTHETIC RACE WINNER")
                else:
                    self.assertTrue(output.is_symlink())
                    self.assertEqual(output.readlink(), target)
                    if kind == "symlink":
                        self.assertEqual([path.name for path in target.iterdir()], ["existing.txt"])
                        self.assertEqual((target / "existing.txt").read_bytes(), b"SYNTHETIC RACE WINNER")
                    else:
                        self.assertFalse(target.exists())
                self.assert_no_staging()

    def test_mid_copy_write_failure_retains_private_partial_destination_and_cleans_stage(self):
        original_copy, original_write = builder._copy_staged_files, builder.os.write
        copying = False
        write_count = 0

        def copy(source_fd, destination_fd):
            nonlocal copying
            copying = True
            return original_copy(source_fd, destination_fd)

        def write(descriptor, raw):
            nonlocal write_count
            if copying:
                write_count += 1
                if write_count == 2:
                    raise OSError(errno.ENOSPC, "SYNTHETIC copy disk full")
            return original_write(descriptor, raw)

        with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library(errno.EINVAL)), \
             patch.object(builder, "_copy_staged_files", side_effect=copy), \
             patch.object(builder.os, "write", side_effect=write):
            with self.assertRaises(OSError) as raised:
                self.build()
        self.assertGreaterEqual(write_count, 2)
        self.assertRegex(str(raised.exception).lower(), r"partial|incomplete|retained")
        self.assertTrue(self.output.is_dir())
        files = [path for path in self.output.rglob("*") if path.is_file()]
        self.assertGreaterEqual(len(files), 1)
        self.assertTrue(any(path.stat().st_size > 0 for path in files))
        for path in (self.output, *self.output.rglob("*")):
            self.assertEqual(stat.S_IMODE(path.lstat().st_mode),
                             0o700 if path.is_dir() else 0o600)
        self.assert_no_staging()

    def test_existing_destination_file_encountered_during_copy_is_not_overwritten(self):
        original = builder._copy_staged_files
        injected = False

        def copy(source_fd, destination_fd):
            nonlocal injected
            if not injected:
                injected = True
                descriptor = os.open("manifest.json", os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                                     0o600, dir_fd=destination_fd)
                try:
                    os.write(descriptor, b"SYNTHETIC FILE RACE WINNER")
                finally:
                    os.close(descriptor)
            return original(source_fd, destination_fd)

        with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library(errno.EINVAL)), \
             patch.object(builder, "_copy_staged_files", side_effect=copy):
            with self.assertRaises(OSError):
                self.build()
        self.assertEqual((self.output / "manifest.json").read_bytes(), b"SYNTHETIC FILE RACE WINNER")
        self.assert_no_staging()

    def test_copied_directory_fsync_failure_does_not_report_success(self):
        original = builder.os.fsync
        failure_injected = False

        def fsync(descriptor):
            nonlocal failure_injected
            if self.output.exists():
                opened, output = os.fstat(descriptor), self.output.stat()
                if (stat.S_ISDIR(opened.st_mode)
                        and (opened.st_dev, opened.st_ino) == (output.st_dev, output.st_ino)):
                    failure_injected = True
                    raise OSError(errno.EIO, "SYNTHETIC copied-directory fsync failure")
            return original(descriptor)

        with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library(errno.EINVAL)), \
             patch.object(builder.os, "fsync", side_effect=fsync):
            with self.assertRaises(OSError):
                self.build()
        self.assertTrue(failure_injected)
        self.assertTrue(self.output.is_dir())
        self.assert_no_staging()

    def test_parent_directory_fsync_failure_retains_destination_without_success(self):
        original = builder._sync_directory

        def sync(path):
            if Path(path) == self.root:
                raise OSError(errno.EIO, "SYNTHETIC parent-directory fsync failure")
            return original(path)

        with patch.object(builder.ctypes, "CDLL", return_value=self.rename_library(errno.EINVAL)), \
             patch.object(builder, "_sync_directory", side_effect=sync):
            with self.assertRaises(OSError):
                self.build()
        self.assertTrue(self.output.is_dir())
        self.assertEqual((self.output / "manifest.json").read_bytes(), forms.json_bytes(self.package))
        self.assert_no_staging()


class ReturnIntakeTests(unittest.TestCase):
    """Pure synthetic submissions: never read, repair, publish, or freeze a form."""

    def setUp(self):
        package, _, _ = synthetic_inputs()
        self.package_sha256 = forms.digest(forms.json_bytes(package))
        self.disagreements = {row["opaque_id"] for row in package["records"]}
        self.original_ids = {"A": "SYNTHETIC-NOT-A-HUMAN-A",
                             "B": "SYNTHETIC-NOT-A-HUMAN-B"}
        self.third_id = "SYNTHETIC-NOT-A-HUMAN-THIRD"
        self.envelope = {
            "schema": "mise.D.blinded-adjudication-submission.v1",
            "package_sha256": self.package_sha256,
            "annotation": {
                "schema": "mise.D.blind-disagreement-adjudication.v1",
                "annotation_status": "COMPLETED", "rater_id": self.third_id,
                "rater_kind": "HUMAN", "independent_blinded": True,
                "records": [complete_row(row["opaque_id"]) for row in package["records"]],
            },
            "attestations": {"genuine_third_human": True,
                             "did_not_annotate_original_assignments": True,
                             "no_forbidden_materials_viewed": True},
        }

    def validate(self, **overrides):
        return builder.validate_submission(
            overrides.get("envelope", self.envelope),
            package_sha256=overrides.get("package_sha256", self.package_sha256),
            expected_adjudicator_id=overrides.get("expected_adjudicator_id", self.third_id),
            expected_rater_ids=overrides.get("expected_rater_ids", self.original_ids),
            disagreement_ids=overrides.get("disagreement_ids", self.disagreements))

    def reject(self, **overrides):
        before = deepcopy((self.envelope, self.original_ids, self.disagreements))
        with self.assertRaises((ValueError, PermissionError)):
            self.validate(**overrides)
        self.assertEqual(before, (self.envelope, self.original_ids, self.disagreements))

    def test_valid_completed_submission_returns_independent_inner_copy_without_writes(self):
        before = deepcopy((self.envelope, self.original_ids, self.disagreements))
        with patch.object(Path, "write_bytes", side_effect=AssertionError("No publication")), \
             patch.object(builder, "_publish_directory", side_effect=AssertionError("No freeze")):
            result = self.validate()
        self.assertEqual(result, self.envelope["annotation"])
        self.assertEqual(before, (self.envelope, self.original_ids, self.disagreements))
        self.assertIsNot(result, self.envelope["annotation"])
        self.assertIsNot(result["records"], self.envelope["annotation"]["records"])
        self.assertIsNot(result["records"][0], self.envelope["annotation"]["records"][0])
        result["records"][0]["rationale"] = "SYNTHETIC DERIVED-COPY CHANGE"
        self.assertEqual(before, (self.envelope, self.original_ids, self.disagreements))

    def test_return_package_hash_must_match_confirmed_current_manifest(self):
        for invalid in (None, "", "f" * 63, "F" * 64, "g" * 64, "f" * 64):
            with self.subTest(package_sha256=invalid):
                envelope = deepcopy(self.envelope)
                envelope["package_sha256"] = invalid
                self.reject(envelope=envelope)
                self.reject(package_sha256=invalid)

    def test_return_attestations_require_each_literal_true(self):
        for field in self.envelope["attestations"]:
            for invalid in (False, 0, 1, "true", None):
                with self.subTest(field=field, value=invalid):
                    envelope = deepcopy(self.envelope)
                    envelope["attestations"][field] = invalid
                    self.reject(envelope=envelope)

    def test_return_attestations_reject_missing_extra_or_nonmapping_values(self):
        for field in self.envelope["attestations"]:
            with self.subTest(missing=field):
                envelope = deepcopy(self.envelope)
                del envelope["attestations"][field]
                self.reject(envelope=envelope)
        for invalid in (None, [], True,
                        {**self.envelope["attestations"], "scientific_freeze_approved": True}):
            with self.subTest(attestations=invalid):
                envelope = deepcopy(self.envelope)
                envelope["attestations"] = invalid
                self.reject(envelope=envelope)

    def test_return_envelope_requires_exact_wrapper_and_schema(self):
        for field in self.envelope:
            with self.subTest(missing=field):
                envelope = deepcopy(self.envelope)
                del envelope[field]
                self.reject(envelope=envelope)
        for invalid in (None, [], "SYNTHETIC NOT AN ENVELOPE",
                        {**self.envelope, "original_answers": []},
                        {**self.envelope, "schema": "unexpected.schema"}):
            with self.subTest(value=invalid):
                self.reject(envelope=invalid)

    def test_return_original_rater_cannot_claim_to_be_independent_third_human(self):
        for original in self.original_ids.values():
            for identity in (original, original.lower()):
                with self.subTest(identity=identity):
                    envelope = deepcopy(self.envelope)
                    envelope["annotation"]["rater_id"] = identity
                    self.reject(envelope=envelope, expected_adjudicator_id=identity)

    def test_return_expected_original_identities_must_be_two_distinct_valid_humans(self):
        for invalid in (None, [], {"A": self.original_ids["A"]},
                        {**self.original_ids, "C": "SYNTHETIC EXTRA"},
                        {"A": self.original_ids["A"], "B": self.original_ids["A"].lower()},
                        {"A": "", "B": self.original_ids["B"]}):
            with self.subTest(expected_rater_ids=invalid):
                self.reject(expected_rater_ids=invalid)

    def test_return_inner_form_must_be_completed_independent_human_with_confirmed_identity(self):
        for field, invalid in (("annotation_status", "DRAFT"), ("rater_kind", "AI"),
                               ("independent_blinded", False), ("independent_blinded", 1),
                               ("rater_id", "SYNTHETIC-UNCONFIRMED-THIRD"),
                               ("schema", "unexpected.schema"), ("records", None)):
            with self.subTest(field=field, invalid=invalid):
                envelope = deepcopy(self.envelope)
                envelope["annotation"][field] = invalid
                self.reject(envelope=envelope)

    def test_return_partial_agreed_or_duplicate_rows_cannot_change_dispute_scope(self):
        rows = self.envelope["annotation"]["records"]
        agreed = complete_row(hashlib.sha256(b"SYNTHETIC AGREED NOT ASSIGNED").hexdigest())
        invalid_sets = ([], rows[:-1], [rows[0], rows[0], rows[2]],
                        [agreed, *rows[1:]], [*rows, agreed])
        for invalid in invalid_sets:
            with self.subTest(records=invalid):
                envelope = deepcopy(self.envelope)
                envelope["annotation"]["records"] = deepcopy(invalid)
                self.reject(envelope=envelope)

    def test_return_rejects_changed_response_schema_or_incomplete_judgment(self):
        for mutation in (
            lambda row: row.pop("rationale"),
            lambda row: row.__setitem__("rationale", "   "),
            lambda row: row.__setitem__("category", None),
            lambda row: row.__setitem__("cue", "INVALID"),
            lambda row: row.__setitem__("target_visibility", "INVALID"),
            lambda row: row.__setitem__("original_answer", "SYNTHETIC FORBIDDEN"),
        ):
            with self.subTest(mutation=mutation):
                envelope = deepcopy(self.envelope)
                mutation(envelope["annotation"]["records"][0])
                self.reject(envelope=envelope)

    def test_return_expected_disputes_are_nonempty_unique_valid_opaque_ids(self):
        first = next(iter(self.disagreements))
        for invalid in (None, [], set(), [first, first], ["g" * 64], ["a" * 63],
                        ["A" * 64], first, {first: True},
                        [hashlib.sha256(f"SYNTHETIC EXCESS {i}".encode()).hexdigest()
                         for i in range(201)]):
            with self.subTest(disagreement_ids=invalid):
                self.reject(disagreement_ids=invalid)


if __name__ == "__main__":
    unittest.main()
