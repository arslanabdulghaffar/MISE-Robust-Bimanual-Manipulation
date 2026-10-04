"""Pure Experiment-D design checks. No model, simulator or scientific-data loader.

Statistical functions explicitly accept SYNTHETIC fixtures only. These are
design-contract prototypes, not an authorized production analysis pipeline.
"""
from __future__ import annotations

import hashlib
import math
import random
from collections import defaultdict

FIT_SEEDS = (42, 123, 2026, 3407, 7777)
CELLS = ("P0", "P1", "V0", "V1")
FLAGS = ("execution_authorized", "training_authorized", "study_collection_authorized",
         "model_inference_authorized", "scientific_analysis_authorized")


def validate_draft(protocol):
    if protocol.get("status") != "DRAFT_NOT_EXECUTION_READY":
        raise ValueError("This phase must remain a non-executable draft")
    if any(protocol.get(flag) is not False for flag in FLAGS):
        raise ValueError("Every scientific authorization flag must be explicitly false")


def validate_splits(splits, forbidden=()):
    if set(splits) != {"train", "validation", "final_test"}:
        raise ValueError("Exactly three source splits are required")
    used = set(forbidden)
    for split, sources in splits.items():
        if not sources or any(type(s) is not int for s in sources):
            raise ValueError("Nonempty integer source assignments required")
        if len(sources) != len(set(sources)) or used.intersection(sources):
            raise ValueError(f"Duplicate, historical or cross-split source: {split}")
        used.update(sources)


def factorial_manifest():
    return [{"cell": cell, "fit_seed": seed,
             "target": "progress" if cell.startswith("P") else "validity",
             "augmentation": cell.endswith("1"), "execution_authorized": False}
            for cell in CELLS for seed in FIT_SEEDS]


def assigned_slots(splits):
    """Descriptors only: no state, image, validity or predicted outcome is created."""
    validate_splits(splits)
    return [{"source_seed": seed, "split": split, "boundary": boundary,
             "assignment": assignment, "status": "ASSIGNED"}
            for split, seeds in splits.items() for seed in seeds
            for boundary in (3, 5) for assignment in ("sham", "disturbance")]


def audit_leakage(records):
    fields = ("environment_seed", "source_trajectory", "snapshot_identity",
              "descendant_identity", "native_image_sha256", "decoded_rgb_sha256",
              "resized_rgb_sha256", "augmentation_parent_sha256")
    seen = defaultdict(dict)
    for row in records:
        split = row["split"]
        if split not in {"train", "validation", "final_test"}:
            raise ValueError("Unknown split")
        for field in fields:
            value = row.get(field)
            if value is None:
                continue
            if value in seen[field] and seen[field][value] != split:
                raise ValueError(f"Cross-split identity collision: {field}")
            seen[field][value] = split
    return True


def authorization(prediction, eligible, completed):
    if any(type(x) is not int for x in (prediction, eligible, *completed)):
        raise ValueError("Phase IDs must be integers")
    if prediction not in range(7) or eligible not in range(1, 7):
        raise ValueError("Unknown prediction/eligible phase")
    latest = max((x for x in completed if 1 <= x <= 6), default=None)
    legal = sorted({eligible, latest} - {None})
    route = ("eligible_phase" if prediction == eligible else
             "completed_phase_progress" if prediction == latest else "rejected")
    return {"legal_set": legal, "accepted": route != "rejected", "route": route,
            "latest_completed_phase": latest}


def augmentation_draw(fit_seed, epoch, image_identity):
    """Parameter scheduling only; does not read or transform an image.

    P1/V1 share draws. No target, split outcome or cell name enters this RNG key.
    Multiple command records for one D2 image share its epoch-specific draw.
    """
    key = f"mise-D-photo-v1|{fit_seed}|{epoch}|{image_identity}".encode()
    rng = random.Random(int.from_bytes(hashlib.sha256(key).digest()[:8], "big"))
    apply = rng.random() < 0.8
    factors = {"brightness": rng.uniform(.8, 1.2), "contrast": rng.uniform(.7, 1.3),
               "saturation": rng.uniform(.8, 1.2)}
    order = list(factors)
    rng.shuffle(order)
    return {"apply": apply, "factors": factors, "order": order}


def _synthetic(rows):
    if not rows or any(row.get("synthetic_fixture") is not True for row in rows):
        raise ValueError("Only explicitly synthetic fixtures are allowed in this prototype")


def metric_denominators(rows):
    _synthetic(rows)
    result = {"valid_accept": 0, "valid_reject": 0, "invalid_accept": 0,
              "invalid_reject": 0, "non_evaluable": 0, "missing_prediction": 0,
              "known_valid_truth": 0, "known_invalid_truth": 0,
              "missing_valid_prediction": 0, "missing_invalid_prediction": 0}
    for row in rows:
        if row["truth"] not in {"VALID", "INVALID"}:
            result["non_evaluable"] += 1
            continue
        result["known_" + row["truth"].lower() + "_truth"] += 1
        if type(row.get("accepted")) is not bool:
            result["missing_prediction"] += 1
            result["missing_" + row["truth"].lower() + "_prediction"] += 1
            continue
        key = row["truth"].lower() + ("_accept" if row["accepted"] else "_reject")
        result[key] += 1
    nv = result["valid_accept"] + result["valid_reject"]
    ni = result["invalid_accept"] + result["invalid_reject"]
    result.update(valid_complete_prediction_denominator=nv, invalid_complete_prediction_denominator=ni,
                  balanced_monitoring_accuracy=None)
    if nv and ni and not result["missing_prediction"]:
        result["balanced_monitoring_accuracy"] = .5 * (result["valid_accept"]/nv + result["invalid_reject"]/ni)
    return result


def primary_gate(rows, assigned_sources):
    """All B3 assigned pairs must be generated/known; no available-case substitute."""
    _synthetic(rows)
    if any(r["generation"] == "INTEGRITY_FAILURE" for r in rows):
        return "WITHHELD_INTEGRITY_FAILURE"
    expected = {(s, a) for s in assigned_sources for a in ("sham", "disturbance")}
    b3 = [r for r in rows if r["boundary"] == 3]
    keys = [(r["source"], r["assignment"]) for r in b3]
    if len(keys) != len(set(keys)):
        raise ValueError("Duplicate B3 slot")
    if set(keys) != expected:
        return "WITHHELD_INCOMPLETE_B3_ASSIGNMENT"
    if any(r["generation"] != "GENERATED" or r["truth"] not in {"VALID", "INVALID"} for r in b3):
        return "WITHHELD_MISSING_OR_UNKNOWN_B3"
    required = {(c, s) for c in CELLS for s in FIT_SEEDS}
    if any(set(r["decisions"]) != required or
           any(type(x) is not bool for x in r["decisions"].values()) for r in b3):
        return "WITHHELD_INCOMPLETE_PANEL"
    return "ELIGIBILITY_AND_SUPPORT_CHECK_STILL_REQUIRED"


def cluster_draws(rows, sources, replicates=100, seed=271828):
    _synthetic(rows)
    if len(sources) != len(set(sources)) or not sources:
        raise ValueError("Unique assigned source list required")
    if any(row["source"] not in sources for row in rows):
        raise ValueError("Unassigned source")
    rng = random.Random(seed)
    clusters = {s: [r for r in rows if r["source"] == s] for s in sources}
    return [(draw, [r for s in draw for r in clusters[s]])
            for draw in [tuple(rng.choice(sources) for _ in sources) for _ in range(replicates)]]


def factorial_effects(cell_values, *, synthetic_fixture=False):
    if synthetic_fixture is not True:
        raise ValueError("Synthetic arithmetic fixture required")
    p0, p1, v0, v1 = (cell_values[c] for c in CELLS)
    return {"supervision_no_aug": v0-p0, "supervision_aug": v1-p1,
            "augmentation_progress": p1-p0, "augmentation_validity": v1-v0,
            "interaction": (v1-p1)-(v0-p0)}


def synthetic_interval(values, *, synthetic_fixture=False):
    """Synthetic-only caller; linear empirical percentiles, not a scientific CI."""
    if synthetic_fixture is not True:
        raise ValueError("Synthetic arithmetic fixture required")
    if not values or any(v is None for v in values):
        return {"interval": None, "status": "WITHHELD_UNDEFINED"}
    if any(not math.isfinite(v) for v in values):
        raise ValueError("Nonfinite draw")
    if min(values) == max(values):
        return {"interval": None, "status": "WITHHELD_ZERO_EMPIRICAL_VARIATION"}
    ordered = sorted(values)
    def quantile(q):
        i = (len(ordered)-1)*q
        lo, hi = math.floor(i), math.ceil(i)
        return ordered[lo] + (ordered[hi]-ordered[lo])*(i-lo)
    return {"interval": [quantile(.025), quantile(.975)], "status": "SYNTHETIC_ONLY"}
