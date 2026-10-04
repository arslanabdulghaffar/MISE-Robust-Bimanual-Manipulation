"""Bounded NON-STUDY model commissioning with generated RGB fixtures only.

Run only after pure tests and the explicit commissioning protocol are sealed.
No historical or Experiment-D scientific images/labels are read by this tool.
"""
from pathlib import Path
import argparse
import hashlib
import json
import time

from mise.learning import reviewer_round2_d_models as d
from mise.reviewer_round2_d_authority import repo_path


def fixture_images(directory, permit):
    d.revalidate(permit, "training")
    import yaml
    import numpy as np
    from PIL import Image
    identities = yaml.safe_load(permit.protocol.read_text())["commissioning_seeds"]["synthetic"]
    if len(identities) != 4:
        raise ValueError("Exactly four reserved synthetic commissioning identities required")
    directory.mkdir(parents=True, exist_ok=False)
    boundary, progress = [], []
    for split, seed in (("train", identities[0]), ("validation", identities[1])):
        for phase in (3, 5):
            for assignment, truth in (("sham", "VALID"), ("disturbance", "INVALID")):
                key = f"synthetic-{seed}-{phase}-{assignment}"
                # Random colored pixels are operational fixtures, not simulated
                # robot states. The seed fixes construction, never outcomes.
                rng = np.random.default_rng(int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big"))
                image = Image.fromarray(rng.integers(0, 256, (256, 256, 3), dtype=np.uint8))
                path = directory / f"{key}.png"
                with path.open("xb") as stream:
                    image.save(stream, format="PNG")
                boundary.append({"record_id": key, "split": split, "source_seed": seed,
                                 "source_trajectory": f"synthetic-{seed}", "snapshot_identity": f"synthetic-{seed}-{phase}",
                                 "descendant_identity": key, "boundary": phase, "assignment": assignment,
                                 "native_image": str(path.relative_to(d.ROOT)), "native_image_sha256": d.file_sha256(path),
                                 "decoded_rgb_sha256": d.decoded_hash(image), "progress_target": phase,
                                 "physical_validity": truth, "eligible_phase": phase,
                                 "completed_ids": [1, 7, 2] if phase == 3 else [1, 7, 2, 3, 4],
                                 "command": d.COMMAND, "synthetic_fixture": True})
    # D2 synthetic catalog examples contain every original label, with repeated
    # image/command variants to exercise common per-image augmentation draws.
    for split, seed in (("train", identities[2]), ("validation", identities[3])):
        for phase in range(1, 7):
            key = f"synthetic-{seed}-progress-{phase}"
            rng = np.random.default_rng(int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big"))
            image = Image.fromarray(rng.integers(0, 256, (256, 256, 3), dtype=np.uint8))
            path = directory / f"{key}.png"
            with path.open("xb") as stream:
                image.save(stream, format="PNG")
            for kind, label, command in (("full_task", phase, d.COMMAND),
                                         ("matching_skill", phase, "Pass the spoon from arm A to arm B."),
                                         ("blocked_skill", 0, "Place the fork on the left with arm A.")):
                progress.append({"record_id": key + "-" + kind, "split": split, "source_seed": seed,
                                 "native_image": str(path.relative_to(d.ROOT)), "native_image_sha256": d.file_sha256(path),
                                 "decoded_rgb_sha256": d.decoded_hash(image), "command": command,
                                 "progress_target": label, "synthetic_fixture": True})
    bpath, ppath = directory / "boundary_manifest.json", directory / "progress_manifest.json"
    d.write_new(bpath, {"schema": "mise.D.boundary.records.v1", "purpose": "NON_STUDY_COMMISSIONING", "records": boundary})
    d.write_new(ppath, {"schema": "mise.D.synthetic.progress.records.v1", "purpose": "NON_STUDY_COMMISSIONING", "records": progress})
    return bpath, ppath


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--protocol", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--pretrained-weights", type=Path, required=True)
    p.add_argument("--device", default="cuda")
    p.add_argument("--initialization-only", action="store_true")
    a = p.parse_args(argv)
    output = repo_path(a.output)
    permit = d.model_authority("training", mode="commissioning", protocol=a.protocol, output=output, population="d1")
    if output != permit.output:
        raise PermissionError("Canonical commissioning output differs from authorized output")
    a.output = permit.output
    if a.output.exists():
        raise FileExistsError("Commissioning attempt exists; preserve it")
    # Authorization and exclusive destination check precede Torch imports.
    began = time.monotonic()
    hashes = {}
    for fit_seed in d.FIT_SEEDS:
        panel, hashes[str(fit_seed)] = d.build_d1_panel(permit, fit_seed, a.pretrained_weights)
        del panel
    report = {"purpose": "NON_STUDY_COMMISSIONING", "scientific_result": False,
              "shared_initialization": hashes, "fits": {}, "inference": {}}
    if a.initialization_only:
        a.output.mkdir(parents=True, exist_ok=False)
        d.write_new(a.output / "initialization.json", report)
        return
    bpath, ppath = fixture_images(a.output / "synthetic_fixtures", permit)
    for cell in (*d.CELLS, "D2_augmented"):
        output = a.output / cell
        family = "d2" if cell == "D2_augmented" else "d1"
        fitpermit = d.model_authority("training", mode="commissioning", protocol=a.protocol, output=output, population=family)
        rows, binding = d.load_d2_rows(ppath, fitpermit) if family == "d2" else d.load_boundary_manifest(bpath, fitpermit, training=True)
        result = d.train_records(fitpermit, rows, cell=cell, fit_seed=42, pretrained=a.pretrained_weights, device=a.device, data_binding=binding)
        report["fits"][cell] = {"checkpoint": str((output / "checkpoint.pt").relative_to(d.ROOT)),
                                "sha256": result["checkpoint_sha256"], "best_epoch": result["best_epoch"],
                                "optimizer_updates": result["optimizer_updates"], "status": result["status"]}
        ipermit = d.model_authority("inference", mode="commissioning", protocol=a.protocol,
                                    output=a.output / f"inference_{cell}.json", population="d1")
        inference = d.infer_boundary(ipermit, bpath, output / "checkpoint.pt", result["checkpoint_sha256"], device=a.device)
        if len(inference["records"]) != 8 * 5 or any(r["cell"] != cell for r in inference["records"]):
            raise RuntimeError("Commissioning inference schema/grid contract failed")
        report["inference"][cell] = {"records": len(inference["records"]), "output": str(ipermit.output.relative_to(d.ROOT)),
                                     "sha256": d.file_sha256(ipermit.output)}
        print(json.dumps({"cell": cell, "status": "NON_STUDY_COMMISSIONED", "best_epoch": result["best_epoch"]}), flush=True)
    report["status"] = "PASS_NON_STUDY_ONLY"
    report["wall_seconds"] = time.monotonic() - began
    d.write_new(a.output / "model_commissioning.json", report)


if __name__ == "__main__":
    main()
