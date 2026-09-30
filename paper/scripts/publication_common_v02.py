"""Publication-only helpers. Read frozen inputs; never execute robotics code."""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_SHA = "c9e89153fe4fcde1afa4720f800f681efcbad108"
VERSION = "0.2"
PALETTE = {
    "learned": "#0072B2", "deterministic": "#E69F00",
    "evaluation": "#009E73", "failure": "#D55E00",
    "secondary": "#CC79A7", "muted": "#6B7280", "light": "#E5E7EB",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_bytes(relative: str) -> bytes:
    """Require a byte-identical input present in the declared research tree."""
    path = ROOT / relative
    saved = subprocess.check_output(["git", "show", f"{BASE_SHA}:{relative}"], cwd=ROOT)
    actual = path.read_bytes()
    if actual != saved:
        raise ValueError(f"Frozen input differs from Git: {relative}")
    return actual


def load_json(relative: str):
    return json.loads(frozen_bytes(relative))


def source(relative: str, fields, units: str, transformations=None) -> dict:
    data = frozen_bytes(relative)
    return {"path": relative, "sha256": hashlib.sha256(data).hexdigest(),
            "fields": fields, "sample_units": units,
            "transformations": transformations or []}


def configure_style() -> None:
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.titlesize": 11, "axes.labelsize": 10,
        "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9,
        "figure.titlesize": 14, "axes.spines.top": False,
        "axes.spines.right": False, "svg.fonttype": "none",
        "svg.hashsalt": "mise-publication-v02", "pdf.fonttype": 42,
        "savefig.facecolor": "white", "figure.facecolor": "white",
    })


def _output(path: Path, content: bytes) -> None:
    """Refuse any pre-existing frozen Git target; update only this paper version."""
    path = path.resolve()
    relative = path.relative_to(ROOT).as_posix()
    allowed = ("paper/figures/v0.2/", "paper/tables/v0.2/")
    if not relative.startswith(allowed):
        raise ValueError(f"Not a publication output: {relative}")
    tracked = subprocess.run(["git", "cat-file", "-e", f"{BASE_SHA}:{relative}"],
                             cwd=ROOT, capture_output=True).returncode == 0
    if tracked:
        raise ValueError(f"Refusing to overwrite frozen file: {relative}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def _manifest(stem: str, kind: str, files: list[Path], details: dict) -> dict:
    return {"schema": "mise.publication.provenance.v1", "version": VERSION,
            "asset": stem, "kind": kind, "frozen_research_head": BASE_SHA,
            "new_experiments": False,
            "statistics_scope": "Extraction or descriptive recomputation from frozen records only.",
            **details,
            "outputs": [{"path": p.relative_to(ROOT).as_posix(), "sha256": sha256(p),
                         "bytes": p.stat().st_size} for p in files]}


def save_figure(fig, stem: str, provenance: dict) -> None:
    import io
    out = ROOT / "paper/figures/v0.2"
    paths = []
    for extension in ("svg", "pdf", "png"):
        path = out / f"{stem}.{extension}"
        stream = io.BytesIO()
        metadata = ({"Date": None} if extension == "svg" else
                    {"CreationDate": None, "ModDate": None} if extension == "pdf" else {})
        fig.savefig(stream, format=extension, dpi=240, bbox_inches="tight", metadata=metadata)
        _output(path, stream.getvalue())
        paths.append(path)
    manifest = _manifest(stem, "figure", paths, provenance)
    _output(out / f"{stem}.provenance.json", (json.dumps(manifest, indent=2, ensure_ascii=False)+"\n").encode())


def save_table(stem: str, markdown: str, data: dict, provenance: dict) -> None:
    out = ROOT / "paper/tables/v0.2"
    paths = [out / f"{stem}.md", out / f"{stem}.json"]
    _output(paths[0], (markdown.rstrip()+"\n").encode())
    _output(paths[1], (json.dumps(data, indent=2, ensure_ascii=False)+"\n").encode())
    manifest = _manifest(stem, "table", paths, provenance)
    _output(out / f"{stem}.provenance.json", (json.dumps(manifest, indent=2, ensure_ascii=False)+"\n").encode())


def wilson(k: int, n: int) -> list[float]:
    if not 0 <= k <= n or n <= 0:
        raise ValueError((k, n))
    z = 1.959963984540054
    p = k / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [max(0., c-h), min(1., c+h)]


def paired(reference, candidate) -> dict:
    a = {r["seed"]: bool(r["success"]) for r in reference}
    b = {r["seed"]: bool(r["success"]) for r in candidate}
    if a.keys() != b.keys() or len(a) != len(reference) or len(b) != len(candidate):
        raise ValueError("Matched seed sets differ or contain duplicates")
    counts = [sum(a[s] and b[s] for s in a), sum(a[s] and not b[s] for s in a),
              sum(not a[s] and b[s] for s in a), sum(not a[s] and not b[s] for s in a)]
    discordant = counts[1]+counts[2]
    p = 1. if not discordant else min(1., 2*sum(math.comb(discordant, i)
                 for i in range(min(counts[1], counts[2])+1))/2**discordant)
    return {"transition_counts_order": ["both", "reference_only", "candidate_only", "neither"],
            "transition_counts": counts, "matched_environments": len(a),
            "candidate_minus_reference_pp": 100*(counts[2]-counts[1])/len(a),
            "exact_two_sided_mcnemar_p": p}


def table_md(headers, rows) -> str:
    return "\n".join(["| " + " | ".join(map(str, headers)) + " |",
                      "| " + " | ".join("---" for _ in headers) + " |"] +
                     ["| " + " | ".join(map(str, row)) + " |" for row in rows])
