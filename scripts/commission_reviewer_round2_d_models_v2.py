#!/usr/bin/env python3
"""Observation-only wrapper around the approved synthetic model commissioning.

No scientific source, training recipe or random stream is changed. The original
entry point receives the original arguments. All patched calls forward their
arguments and original return objects unchanged. Runtime imports and execution
occur only after the commissioning authority and fixed destination are checked.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import inspect
import json
import os
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise.reviewer_round2_d_authority import ROOT, repo_path, sha256, write_new

OUTPUT = ROOT / "artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2/training_smoke"
CELLS = ("P0", "P1", "V0", "V1", "D2_augmented")
FITS = (42, 123, 2026, 3407, 7777)
FACTORS = {"brightness": (.8, 1.2), "contrast": (.7, 1.3), "saturation": (.8, 1.2)}
SCIENTIFIC_ROOTS = ("data/reviewer_round2_experiment_d_v1", "artifacts/models/reviewer_round2_experiment_d_v1",
                    "artifacts/research/reviewer_round2_experiment_d_v1")


def require(value, message):
    if not value:
        raise RuntimeError("COMMISSIONING_WITNESS_FAILED: " + message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def tensor_digest(value):
    return hashlib.sha256(value.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def rng_snapshot(train_code):
    """Read existing streams without seeding, advancing or initializing CUDA."""
    result = {"python_global": digest(random.getstate())}
    np, torch = sys.modules.get("numpy"), sys.modules.get("torch")
    require(np is not None and torch is not None, "Training RNG modules not initialized")
    state = np.random.get_state()
    result["numpy_global"] = digest([state[0], hashlib.sha256(state[1].tobytes()).hexdigest(), *state[2:]])
    result["torch_cpu"] = tensor_digest(torch.get_rng_state())
    result["torch_cuda"] = [tensor_digest(s) for s in torch.cuda.get_rng_state_all()] if torch.cuda.is_initialized() else "NOT_INITIALIZED_NO_INITIALIZATION_REQUESTED"
    frame = inspect.currentframe()
    try:
        while frame is not None and frame.f_code is not train_code:
            frame = frame.f_back
        if frame is None:
            result["isolated_dropout"] = "NOT_IN_TRAINING_FRAME"
            result["loader_generators"] = "NOT_IN_TRAINING_FRAME"
        else:
            local = frame.f_locals
            dropout = local.get("dropout")
            result["isolated_dropout"] = {"cpu": tensor_digest(dropout.cpu),
                "cuda": tensor_digest(dropout.cuda) if dropout.cuda is not None else None} if dropout is not None else "D2_USES_GLOBAL_DROPOUT_STREAM"
            loaders = local.get("loaders", {})
            require(set(loaders) == {"train", "validation"}, "Active training DataLoader generators unavailable")
            result["loader_generators"] = {name: tensor_digest(loader.generator.get_state()) for name, loader in loaders.items()}
    finally:
        del frame
    return result


def check_draw(draw):
    require(isinstance(draw, dict) and set(draw) == {"apply", "factors", "order"}, "Augmentation schema changed")
    require(type(draw["apply"]) is bool and set(draw["factors"]) == set(FACTORS), "Augmentation factor schema changed")
    require(len(draw["order"]) == 3 and set(draw["order"]) == set(FACTORS), "Augmentation order is not a three-operator permutation")
    for name, (low, high) in FACTORS.items():
        require(type(draw["factors"][name]) in (int, float) and low <= draw["factors"][name] <= high,
                "Augmentation factor outside frozen bounds")


class Witness:
    def __init__(self, directory, protocol_sha256, *, sink=None):
        self.directory, self.protocol_sha256 = Path(directory), protocol_sha256
        self.sink, self.stream, self.events = sink, None, 0
        self.initialization, self.completed_fits, self.completed_inference = {}, [], []
        self.context, self.inference_cell = None, None
        self.draws, self.command_draws, self.orders = {}, {}, {}
        self.augmentation_calls = self.identity_calls = self.preprocess_calls = self.normalization_checks = 0
        self.rng_checks, self.generator_checks, self.dropout_checks = 0, 0, 0
        self.dataset_counts, self.inference_counts, self.inference_factors = {}, {}, {}

    def emit(self, kind, value):
        row = {"event": kind, "event_index": self.events, "purpose": "NON_STUDY_COMMISSIONING", **value}
        if self.sink is not None:
            self.sink(row)
        else:
            if self.stream is None:
                self.directory.mkdir(parents=True, exist_ok=False)
                self.stream = (self.directory / "live_events.jsonl").open("x", encoding="utf-8")
            self.stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
            self.stream.flush()
            os.fsync(self.stream.fileno())
        self.events += 1

    def initialization_report(self, seed, report):
        hashes = report.get("tensor_hashes", {})
        require(set(hashes) == set(CELLS[:4]), "Initialization panel incomplete")
        require(all({"fusion.4.weight", "fusion.4.bias"} <= set(h) for h in hashes.values()), "Initialization head hashes absent")
        shared = {k: v for k, v in hashes["P0"].items() if k not in ("fusion.4.weight", "fusion.4.bias")}
        require(shared and all({k: v for k, v in h.items() if k not in ("fusion.4.weight", "fusion.4.bias")} == shared for h in hashes.values()),
                "Shared initialization tensor hashes differ")
        require(hashes["P0"] == hashes["P1"] and hashes["V0"] == hashes["V1"], "Within-family initialization head hashes differ")
        require(report.get("parameter_counts") == {"P0":11415623,"P1":11415623,"V0":11414338,"V1":11414338},
                "Seven-versus-two-logit parameter-count contract changed")
        if seed in self.initialization:
            require(self.initialization[seed] == report, "Repeated pre-training initialization differs")
            self.emit("repeated_fit_initialization_matches", {"fit_seed": seed, "tensor_hashes_sha256": digest(hashes)})
            return
        require(seed in FITS and not self.completed_fits, "Unexpected late initialization attestation")
        self.emit("initialization_before_any_fit", {"fit_seed": seed, "report": report})
        if self.sink is None:
            write_new(self.directory / f"initialization_seed_{seed}.json", {
                "purpose":"NON_STUDY_COMMISSIONING", "protocol_sha256":self.protocol_sha256,
                "fit_seed":seed, "published_before_any_fit":True, "report":report})
        self.initialization[seed] = report

    def observe_rng(self, before, after):
        require(before == after, "Augmentation/preprocessing consumed a global, dropout or loader RNG stream")
        self.rng_checks += 1
        if isinstance(before.get("loader_generators"), dict): self.generator_checks += 1
        if isinstance(before.get("isolated_dropout"), dict): self.dropout_checks += 1

    def observe_draw(self, fit_seed, epoch, image_identity, draw, before, after):
        check_draw(draw)
        self.observe_rng(before, after)
        context = self.context
        require(context and context["training"] and context["cell"] in ("P1", "V1", "D2_augmented"), "Unexpected augmentation call context")
        require((fit_seed, epoch, image_identity) == (context["fit_seed"], context["epoch"], context["image_identity"]), "Draw identity differs from actual dataset item")
        key = (fit_seed, epoch, image_identity)
        if context["cell"] in ("P1", "V1"):
            panel = self.draws.setdefault(key, {})
            require(context["cell"] not in panel, "Duplicate boundary image/epoch augmentation")
            panel[context["cell"]] = draw
            if set(panel) == {"P1", "V1"}:
                require(panel["P1"] == panel["V1"], "P1/V1 common augmentation draw failed")
        else:
            panel = self.command_draws.setdefault(key, {})
            require(context["command_sha256"] not in panel, "Duplicate D2 command variant")
            require(not panel or next(iter(panel.values())) == draw, "D2 command variants use different augmentation draws")
            panel[context["command_sha256"]] = draw
        self.augmentation_calls += 1
        self.identity_calls += not draw["apply"]
        self.emit("augmentation_draw", {**context, "draw": draw, "rng_before": before, "rng_after": after})

    def begin_item(self, dataset, index):
        require(self.context is None, "Nested dataset call")
        row = dataset.rows[index]
        self.context = {"cell": dataset.cell, "fit_seed": dataset.seed, "epoch": dataset.epoch,
                        "training": dataset.training, "record_id": row["record_id"],
                        "image_identity": row["decoded_rgb_sha256"], "command_sha256": digest(row.get("command", "Set the table."))}
        key = (dataset.cell, bool(dataset.training), dataset.epoch)
        self.dataset_counts[key] = self.dataset_counts.get(key, 0) + 1
        self.orders.setdefault(key, []).append(row["record_id"])

    def final_report(self):
        require(set(self.initialization) == set(FITS), "Five-seed initialization not durably attested")
        require(self.completed_fits == list(CELLS) and self.completed_inference == list(CELLS), "Five fit/reload/inference paths incomplete")
        require(len(self.draws) == 48 and all(set(v) == {"P1", "V1"} and v["P1"] == v["V1"] for v in self.draws.values()), "Unpaired P1/V1 augmentation observations")
        require(len(self.command_draws) == 72 and all(len(v) == 3 and len({digest(d) for d in v.values()}) == 1 for v in self.command_draws.values()), "D2 three-command common-draw observations incomplete")
        require(self.augmentation_calls == 312, "Actual augmentation call count incomplete")
        require(self.identity_calls > 0 and self.identity_calls < self.augmentation_calls, "Both apply and identity branches must actually occur")
        require(self.rng_checks > 0 and self.generator_checks > 0 and self.dropout_checks > 0, "RNG streams not observed live")
        require(self.preprocess_calls == self.normalization_checks == 1016, "Native/order/resize/normalization witness incomplete")
        for cell in CELLS:
            for epoch in range(1, 13):
                require(self.dataset_counts.get((cell, True, epoch)) == (18 if cell == "D2_augmented" else 4), "Actual train item/epoch control path incomplete")
            # The original validation dataset keeps epoch=1 while each epoch's
            # clean validation loader is traversed. Do not mutate that field.
            require(self.dataset_counts.get((cell, False, 1)) == (216 if cell == "D2_augmented" else 48), "Actual clean validation traversals incomplete")
            require(self.inference_counts.get(cell) == 40, "Actual five-factor inference preprocess grid incomplete")
            require(self.inference_factors.get(cell) == {factor:8 for factor in (1.0,.8,.5,.375,.25)}, "Actual inference factors incomplete")
        for epoch in range(1, 13):
            reference = self.orders[("P0", True, epoch)]
            require(all(self.orders[(cell, True, epoch)] == reference for cell in CELLS[:4]), "D1 matched DataLoader image order differs")
        return {"schema":"mise.D.live-model-commissioning-witness.v2", "purpose":"NON_STUDY_COMMISSIONING",
                "status":"PASS_NON_STUDY_ONLY", "protocol_sha256":self.protocol_sha256,
                "initialization_fit_seeds":list(FITS), "training_fit_seeds":[42],
                "completed_fits":self.completed_fits, "completed_inference":self.completed_inference,
                "inference_calls":sum(self.inference_counts.values()), "augmentation_calls":self.augmentation_calls,
                "identity_branch_calls":self.identity_calls, "p1_v1_matched_image_epoch_groups":len(self.draws),
                "d2_three_command_matched_image_epoch_groups":len(self.command_draws),
                "rng_unchanged_checks":self.rng_checks, "loader_generator_checks":self.generator_checks,
                "isolated_dropout_checks":self.dropout_checks, "native_before_photometry_resize128_normalization_checks":self.normalization_checks,
                "d1_dataloader_order_matched_epochs":12, "clean_validation_passes_per_cell":12,
                "frozen_policy":{"application_probability":.8,"brightness":[.8,1.2],"contrast":[.7,1.3],"saturation":[.8,1.2],"operator_order":"uniform random permutation; unchanged source"},
                "policy_distribution_statistically_estimated":False,"training_metrics_interpreted":False,
                "scientific_result":False,"source_forwarding":"original arguments and original return objects unchanged"}


@contextmanager
def installed_observers(d, witness):
    original = {name:getattr(d, name) for name in ("build_d1_panel", "train_records", "augmentation_draw", "preprocess", "infer_boundary")}
    item = d.RecordDataset.__getitem__
    train_code = original["train_records"].__code__

    def build(*args, **kwargs):
        result = original["build_d1_panel"](*args, **kwargs)
        seed = args[1] if len(args) > 1 else kwargs["fit_seed"]
        expected = {"P0":7,"P1":7,"V0":2,"V1":2}
        require({cell:model.config.classes for cell,model in result[0].items()} == expected
                and {cell:model.fusion[4].out_features for cell,model in result[0].items()} == expected,
                "Actual panel output dimensions changed")
        witness.initialization_report(seed, result[1])
        return result

    def train(*args, **kwargs):
        require(set(witness.initialization) == set(FITS), "All initialization witnesses must be published before the first fit")
        result = original["train_records"](*args, **kwargs)
        require(result.get("status") == "complete" and [r.get("epoch") for r in result.get("epochs_recorded", [])] == list(range(1,13)), "Original 12-epoch training did not complete")
        witness.completed_fits.append(kwargs["cell"])
        witness.emit("fit_completed_without_metric_interpretation", {"cell":kwargs["cell"], "checkpoint_sha256":result["checkpoint_sha256"], "epochs_completed":12})
        return result

    def getitem(dataset, index):
        witness.begin_item(dataset, index)
        try:
            return item(dataset, index)
        finally:
            witness.context = None

    def draw(*args, **kwargs):
        before = rng_snapshot(train_code)
        result = original["augmentation_draw"](*args, **kwargs)
        after = rng_snapshot(train_code)
        bound = inspect.signature(original["augmentation_draw"]).bind(*args, **kwargs).arguments
        witness.observe_draw(bound["fit_seed"], bound["epoch"], bound["image_identity"], result, before, after)
        return result

    def preprocess(image, *args, **kwargs):
        import numpy as np
        from PIL import Image, ImageEnhance
        require(image.mode == "RGB" and image.size == (256, 256), "Photometry did not receive native 256 RGB")
        augment, contrast = kwargs.get("augment"), kwargs.get("contrast", 1.0)
        context = witness.context
        if context:
            expected_aug = context["training"] and context["cell"] in ("P1", "V1", "D2_augmented")
            require((augment is not None) == expected_aug and contrast == 1.0, "Training/clean-validation photometry changed")
            require(hashlib.sha256(image.tobytes()).hexdigest() == context["image_identity"], "Native item changed before preprocessing")
        before = rng_snapshot(train_code)
        enhance, resize = ImageEnhance._Enhance.enhance, Image.Image.resize
        operations, resized = [], []

        def observed_enhance(operator, factor):
            name = {"Brightness":"brightness", "Contrast":"contrast", "Color":"saturation"}.get(type(operator).__name__)
            require(name is not None and operator.image.size == (256,256) and not resized, "Photometry occurred after resize or with unknown operator")
            result = enhance(operator, factor)
            operations.append((name, factor))
            return result

        def observed_resize(source, size, *resize_args, **resize_kwargs):
            require(source.size == (256,256) and tuple(size) == (128,128), "Preprocessing resize path changed")
            resample = resize_args[0] if resize_args else resize_kwargs.get("resample")
            require(resample == Image.Resampling.BILINEAR, "Preprocessing interpolation changed")
            result = resize(source, size, *resize_args, **resize_kwargs)
            resized.append(result)
            return result

        ImageEnhance._Enhance.enhance, Image.Image.resize = observed_enhance, observed_resize
        try:
            result = original["preprocess"](image, *args, **kwargs)
        finally:
            ImageEnhance._Enhance.enhance, Image.Image.resize = enhance, resize
        after = rng_snapshot(train_code)
        witness.observe_rng(before, after)
        expected = [(name, augment["factors"][name]) for name in augment["order"]] if augment and augment["apply"] else []
        if contrast != 1.0: expected.append(("contrast", contrast))
        require(operations == expected and len(resized) == 1, "Actual operator order/factors/identity branch differ")
        values = np.asarray(resized[0], dtype=np.float32).transpose(2,0,1) / 255.0
        expected_values = (values - np.asarray(d.MEAN,dtype=np.float32)[:,None,None]) / np.asarray(d.STD,dtype=np.float32)[:,None,None]
        require(result.shape == (3,128,128) and result.dtype == np.float32 and np.array_equal(result, expected_values), "Returned resize/normalization values differ")
        witness.preprocess_calls += 1
        witness.normalization_checks += 1
        if witness.inference_cell:
            witness.inference_counts[witness.inference_cell] = witness.inference_counts.get(witness.inference_cell,0) + 1
            factors = witness.inference_factors.setdefault(witness.inference_cell,{})
            factors[contrast] = factors.get(contrast,0) + 1
        witness.emit("native_photometry_resize_normalization", {"context":context, "inference_cell":witness.inference_cell,
            "native_size":[256,256], "actual_operations":operations, "contrast":contrast,
            "resize":[128,128], "normalized_shape":[3,128,128], "identity_branch":augment is not None and not augment["apply"],
            "rng_before":before,"rng_after":after})
        return result

    def inference(*args, **kwargs):
        checkpoint = args[2] if len(args)>2 else kwargs["checkpoint"]
        cell = Path(checkpoint).parent.name
        require(cell in CELLS and witness.inference_cell is None, "Unexpected inference cell")
        witness.inference_cell = cell
        try:
            result = original["infer_boundary"](*args, **kwargs)
        finally:
            witness.inference_cell = None
        witness.completed_inference.append(cell)
        witness.emit("checkpoint_reload_boundary_inference_completed", {"cell":cell,"records":len(result["records"])})
        return result

    for name, function in (("build_d1_panel",build),("train_records",train),("augmentation_draw",draw),("preprocess",preprocess),("infer_boundary",inference)):
        setattr(d,name,function)
    d.RecordDataset.__getitem__ = getitem
    try:
        yield
    finally:
        for name, function in original.items(): setattr(d,name,function)
        d.RecordDataset.__getitem__ = item


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--pretrained-weights", required=True)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args(argv)
    require(not any((ROOT / path).exists() for path in SCIENTIFIC_ROOTS), "Scientific output/data roots must remain absent")
    from mise.learning import reviewer_round2_d_models as d
    permit = d.model_authority("training",mode="commissioning",protocol=args.protocol,output=repo_path(args.output),population="d1")
    require(permit.output == OUTPUT.resolve(), "V2 witness requires the exact new authorized recovery output")
    require(not permit.output.exists(), "Never reuse a prior commissioning attempt")
    import yaml
    document = yaml.safe_load(permit.protocol.read_text())
    require(document.get("authorized_output_root") == str(OUTPUT.resolve()), "Authority must bind the exact absolute V2 output root")
    witness = Witness(permit.output / "witness", permit.protocol_sha256)
    import commission_reviewer_round2_d_models as original
    try:
        with installed_observers(d,witness):
            original.main(argv)
        report = witness.final_report()
        require(not any((ROOT / path).exists() for path in SCIENTIFIC_ROOTS), "Scientific roots appeared during non-study commissioning")
        if witness.stream is not None:
            witness.stream.close()
            witness.stream = None
        report["live_events"] = {"path":str((witness.directory / "live_events.jsonl").relative_to(ROOT)),
                                 "sha256":sha256(witness.directory / "live_events.jsonl"),"event_count":witness.events}
        write_new(witness.directory / "live_witness.json", report)
        def bound(path):
            return {"path":str(path.relative_to(ROOT)),"sha256":sha256(path)}
        write_new(permit.output / "commissioning_v2.json", {
            "schema":"mise.D.model-commissioning.v2","purpose":"NON_STUDY_COMMISSIONING",
            "status":"PASS_NON_STUDY_ONLY","protocol_sha256":permit.protocol_sha256,
            "model_report":bound(permit.output / "model_commissioning.json"),
            "initialization_attestations":[{"fit_seed":seed,**bound(witness.directory / f"initialization_seed_{seed}.json")} for seed in FITS],
            "augmentation_witness":bound(witness.directory / "live_witness.json"),
            "training_fits":5,"inference_calls":200,"scientific_data_roots_absent":True,
            "scientific_result":False,"process_exit_requires_parent_reap_attestation":True})
    except BaseException as exc:
        if witness.stream is not None:
            witness.stream.close()
            witness.stream = None
        write_new(permit.output / "witness_failure.json", {"purpose":"NON_STUDY_COMMISSIONING",
            "status":"FAILED_OBSERVATION_OR_ORIGINAL_COMMISSIONING", "error":f"{type(exc).__name__}: {exc}",
            "protocol_sha256":permit.protocol_sha256, "outputs_preserved":True,
            "initialization_durably_attested_seeds":sorted(witness.initialization),
            "completed_fits":witness.completed_fits, "completed_inference":witness.completed_inference,
            "event_count":witness.events,"scientific_result":False})
        raise


if __name__ == "__main__":
    main()
