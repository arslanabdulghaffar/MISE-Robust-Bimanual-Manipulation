"""Observation-only witnesses around an already authorized private trainer.

No model, simulator, NumPy, Torch, or RNG API is imported or invoked here.
The caller supplies a private, source-verified copy of the frozen model module.
Wrappers forward each original call exactly once and return its original object.
Worker call logs live outside the scientific model namespace. They are fsynced
in bounded batches, on worker finalization, and before a PASS summary is sealed.
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import math
import multiprocessing.util
import os
from pathlib import Path
import threading

from mise.reviewer_round2_d_stage1_ledger import (
    ROOT, descriptor, path_in_root, read_bound, verify_descriptor, write_new,
)
from mise.reviewer_round2_d_stage1_seals import (
    CELLS, FIT_SEEDS, canonical_hash, digest_valid, validate_initialization,
)

SCHEMA = "mise.D.stage1.live-training-witness.v1"
INIT_SCHEMA = "mise.D.stage1.live-initialization-witness.v1"
DATA_SCHEMA = "mise.D.stage1.live-dataset-witness.v1"
LOG_SCHEMA = "mise.D.stage1.live-worker-calls.v1"
ASSIGNMENTS = "artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger/assignments"
DATA_ROOT = "data/reviewer_round2_experiment_d_v1"
AUGMENTED = ("P1", "V1", "D2_augmented")
RNG_CONTRACT = "mise-D-photo-v1|fit_seed|epoch|sealed_decoded_image_sha256"
SUMMARY_NAME = "training_witness.json"


def require(condition, message):
    if not condition:
        raise ValueError("TRAINING_WITNESS_REJECTED: " + message)


def validate_draw(draw):
    """Inspect the actual result, without drawing from any random generator."""
    require(isinstance(draw, dict) and set(draw) == {"apply", "factors", "order"}, "Draw schema differs")
    require(type(draw["apply"]) is bool, "Application indicator is not boolean")
    limits = {"brightness": (.8, 1.2), "contrast": (.7, 1.3), "saturation": (.8, 1.2)}
    require(isinstance(draw["factors"], dict) and set(draw["factors"]) == set(limits), "Photometry factors differ")
    for name, (lower, upper) in limits.items():
        value = draw["factors"][name]
        require(type(value) in (int, float) and math.isfinite(value) and lower <= value <= upper,
                "Photometry factor outside frozen range: " + name)
    require(isinstance(draw["order"], list) and len(draw["order"]) == 3 and
            set(draw["order"]) == set(limits), "Operators are not one permutation of all three")
    return canonical_hash(draw)


def training_access_guard(event, args):
    """Negative capability installed once by the already authorized child.

    Historical D2 records/checkpoints and current TRAIN/VALIDATION remain legal.
    This hook does not grant authority and does not inspect file contents.
    """
    if event == "import" and args:
        name = str(args[0])
        forbidden = ("mujoco", "dm_control", "robosuite", "gymnasium", "mise.sim",
                     "mise.envs", "mise.reviewer_round2_d_collection")
        require(not any(name == prefix or name.startswith(prefix + ".") for prefix in forbidden),
                "Physical study/simulator import is forbidden during training")
    if event == "open" and args and isinstance(args[0], (str, bytes, Path)):
        value = args[0].decode() if isinstance(args[0], bytes) else args[0]
        path = Path(value).resolve()
        data = (ROOT / DATA_ROOT).resolve()
        if path.is_relative_to(data):
            parts = path.relative_to(data).parts
            require(not any(part in ("final_test", "sealed_outcomes", "annotations") for part in parts),
                    "Final-test/outcome/annotation access is forbidden")
            for part in parts:
                if part.startswith("source_") and part[7:].isdigit():
                    require(14001 <= int(part[7:]) <= 14130, "Unapproved scientific source access")


def _assignment(root, cell, seed):
    require(cell in (*CELLS, "D2_augmented") and type(seed) is int and seed in FIT_SEEDS,
            "Unknown cell/fitting seed")
    return path_in_root(f"{ASSIGNMENTS}/fit_{cell}_{seed}", root)


def _row_metadata(row):
    require(row.get("split") in ("train", "validation"), "Dataset includes a forbidden split")
    require(isinstance(row.get("record_id"), str) and row["record_id"], "Record identity missing")
    require(digest_valid(row.get("decoded_rgb_sha256")) and digest_valid(row.get("native_image_sha256")),
            "Sealed image identities missing")
    command = row.get("command", "Set the table.")
    require(isinstance(command, str), "Text record is not a string")
    return {"record_id": row["record_id"], "decoded_rgb_sha256": row["decoded_rgb_sha256"],
            "native_image_sha256": row["native_image_sha256"],
            "command_sha256": hashlib.sha256(command.encode()).hexdigest()}


def _sync_close(fd):
    os.fsync(fd)
    os.close(fd)


def _verify_tree(value, root):
    if isinstance(value, dict):
        if "path" in value and "sha256" in value:
            verify_descriptor(value, root=root)
        for child in value.values():
            _verify_tree(child, root)
    elif isinstance(value, list):
        for child in value:
            _verify_tree(child, root)


def replay_call_logs(*, root, cell, fit_seed, datasets, call_logs):
    """Replay observational records only; never load an image or checkpoint."""
    require(set(datasets) == {"train", "validation"} and call_logs, "Both datasets and worker logs required")
    metadata = {}
    for split, spec in datasets.items():
        source = read_bound(spec, root=root)
        require(source.get("schema") == DATA_SCHEMA and source.get("cell") == cell and
                source.get("fit_seed") == fit_seed and source.get("split") == split,
                "Dataset witness identity differs")
        rows = source.get("records", [])
        require(rows and source.get("count") == len(rows), "Dataset witness count differs")
        require(len({r["record_id"] for r in rows}) == len(rows), "Duplicate dataset record identities")
        require(all(digest_valid(row.get(key)) for row in rows
                    for key in ("decoded_rgb_sha256", "native_image_sha256", "command_sha256")),
                "Dataset image/command identity invalid")
        metadata[split] = rows
    visits, draws, commands = Counter(), {}, {}
    processes, total = set(), 0
    for spec in call_logs:
        path = verify_descriptor(spec, root=root)
        require(path.name == f"pid_{spec.get('pid')}.jsonl" and spec["pid"] not in processes,
                "Duplicate or mislabeled worker log")
        processes.add(spec["pid"])
        with path.open() as stream:
            header = json.loads(next(stream))
            require(header == {"schema": LOG_SCHEMA, "pid": spec["pid"], "cell": cell, "fit_seed": fit_seed},
                    "Worker log identity differs")
            count = 0
            for line in stream:
                row = json.loads(line)
                require(isinstance(row, list) and len(row) == 4, "Incomplete worker call record")
                split, epoch, index, digest = row
                require(split in metadata and type(epoch) is int and 1 <= epoch <= 12 and
                        type(index) is int and 0 <= index < len(metadata[split]), "Call identity outside fixed dataset/epochs")
                key = (split, epoch, index)
                visits[key] += 1
                require(visits[key] == 1, "Dataset record visited more than once in an epoch")
                augmented = split == "train" and cell in AUGMENTED
                require(digest_valid(digest) if augmented else digest is None,
                        "Missing training draw or corrupted clean/nonaugmented input")
                if augmented:
                    image = metadata[split][index]
                    draw_key = (epoch, image["decoded_rgb_sha256"])
                    require(draw_key not in draws or draws[draw_key] == digest,
                            "Same-image command variants received different augmentation draws")
                    draws[draw_key] = digest
                    commands.setdefault(draw_key, set()).add(image["command_sha256"])
                count += 1
        require(count == spec.get("rows") and count > 0, "Worker call count differs")
        total += count
    expected = {(split, epoch, index) for split, rows in metadata.items()
                for epoch in range(1, 13) for index in range(len(rows))}
    require(set(visits) == expected, "Incomplete twelve-epoch dataset visitation")
    require(total == sum(len(rows) * 12 for rows in metadata.values()), "Unexpected total visitation")
    if cell == "D2_augmented":
        require(any(len(value) > 1 for value in commands.values()), "No actual D2 command-variant sharing witnessed")
    compact = [[epoch, image, digest] for (epoch, image), digest in sorted(draws.items())]
    return {"dataset_counts": {split: len(rows) for split, rows in metadata.items()},
            "total_observed_calls": total, "augmentation_calls": sum(len(metadata["train"]) * 12
                for _ in [None] if cell in AUGMENTED),
            "augmentation_unique_image_epoch_keys": len(draws),
            "augmentation_common_draws_sha256": canonical_hash(compact),
            "command_variants_maximum_per_image_epoch": max(map(len, commands.values()), default=0),
            "worker_pids": sorted(processes)}, draws


class TrainingObserver:
    def __init__(self, module, *, cell, fit_seed, assignment_dir, training_seal, root=ROOT):
        self.module, self.root, self.cell, self.seed = module, Path(root).resolve(), cell, fit_seed
        self.directory = path_in_root(assignment_dir, self.root)
        require(self.directory == _assignment(self.root, cell, fit_seed) and self.directory.is_dir(),
                "Existing exact outer assignment directory required")
        require(set(training_seal) == {"manifest", "audit", "stage1_validation"}, "Exact accepted three-part seal required")
        self.seal = training_seal
        _verify_tree(training_seal, self.root)
        self.parent_pid, self.local = os.getpid(), threading.local()
        self.datasets, self.fds, self.originals = {}, {}, {}
        self.validation_pass, self.init, self.result = 0, None, None
        self.p1, self.p1_draws = None, None
        self.calls_dir = self.directory / "witness_calls"
        require(not self.calls_dir.exists() and not (self.directory / SUMMARY_NAME).exists(), "No observer retry/overwrite")
        if cell == "V1":
            previous = _assignment(self.root, "P1", fit_seed)
            self.p1 = verify_summary(previous, cell="P1", fit_seed=fit_seed, root=self.root)
            p1 = read_bound(self.p1, root=self.root)
            _, self.p1_draws = replay_call_logs(root=self.root, cell="P1", fit_seed=fit_seed,
                datasets=p1["datasets"], call_logs=p1["call_logs"])
        self.calls_dir.mkdir(exist_ok=False)

    def observe_initialization(self, initialization):
        require(os.getpid() == self.parent_pid and self.init is None, "Initialization was repeated or performed by a loader worker")
        digest = validate_initialization(initialization, self.cell)
        previous = []
        for prior in CELLS[:CELLS.index(self.cell)]:
            directory = _assignment(self.root, prior, self.seed)
            summary = read_bound(verify_summary(directory, cell=prior, fit_seed=self.seed, root=self.root), root=self.root)
            witness = read_bound(summary["initialization"], root=self.root)
            require(witness["canonical_initialization_sha256"] == digest,
                    "Live initialization differs from preceding same-seed fit")
            previous.append(summary["initialization"])
        self.init = write_new(self.directory / "initialization_witness.json", {
            "schema": INIT_SCHEMA, "status": "PASS", "cell": self.cell, "fit_seed": self.seed,
            "initialization": initialization, "canonical_initialization_sha256": digest,
            "required_output_classes": {"P0": 7, "P1": 7, "V0": 2, "V1": 2},
            "observed_before_first_epoch": True, "extra_model_constructions": 0,
            "previous_same_seed_initializations": previous}, root=self.root)

    def register_dataset(self, dataset):
        require(os.getpid() == self.parent_pid and dataset.cell == self.cell and dataset.seed == self.seed,
                "Dataset constructed outside its registered fitting process")
        split = "train" if dataset.training else "validation"
        require(split not in self.datasets and dataset.rows and all(row.get("split") == split for row in dataset.rows),
                "Dataset recreated, empty, or contains another split")
        rows = [_row_metadata(row) for row in dataset.rows]
        if self.cell in CELLS:
            manifest = read_bound(self.seal["manifest"], root=self.root)
            expected = [_row_metadata(row) for row in manifest["records"] if row["split"] == split and
                        row.get("generation_status", "GENERATED") == "GENERATED" and row["physical_validity"] in ("VALID", "INVALID")]
            require(rows == expected, "D1 live dataset differs from the identical common sealed mask")
        self.datasets[split] = write_new(self.directory / f"dataset_{split}_witness.json", {
            "schema": DATA_SCHEMA, "cell": self.cell, "fit_seed": self.seed, "split": split,
            "count": len(rows), "records": rows}, root=self.root)

    def record_call(self, split, epoch, index, digest):
        pid = os.getpid()
        if pid not in self.fds:
            path = self.calls_dir / f"pid_{pid}.jsonl"
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            raw = json.dumps({"schema": LOG_SCHEMA, "pid": pid, "cell": self.cell, "fit_seed": self.seed}, sort_keys=True) + "\n"
            os.write(fd, raw.encode()); os.fsync(fd)
            finalizer = multiprocessing.util.Finalize(None, _sync_close, args=(fd,), exitpriority=10)
            self.fds[pid] = [fd, 0, finalizer]
        state = self.fds[pid]
        raw = (json.dumps([split, epoch, index, digest], separators=(",", ":")) + "\n").encode()
        require(os.write(state[0], raw) == len(raw), "Incomplete worker witness write")
        state[1] += 1
        if state[1] % 64 == 0:
            os.fsync(state[0])

    def install(self):
        module, observer = self.module, self
        require(getattr(module, "__name__", "").startswith("mise._"), "Only an isolated private frozen module may be observed")
        self.originals = {"draw": module.augmentation_draw, "init": module.build_d1_panel,
                          "dataset_init": module.RecordDataset.__init__, "getitem": module.RecordDataset.__getitem__,
                          "validate": module._validate}

        def panel(*args, **kwargs):
            result = observer.originals["init"](*args, **kwargs)
            observer.observe_initialization(result[1])
            return result

        def dataset_init(dataset, *args, **kwargs):
            result = observer.originals["dataset_init"](dataset, *args, **kwargs)
            observer.register_dataset(dataset)
            return result

        def draw(seed, epoch, identity):
            context = getattr(observer.local, "current", None)
            require(context is not None and context["split"] == "train" and observer.cell in AUGMENTED,
                    "Augmentation called outside a registered training image")
            require(seed == observer.seed and epoch == context["epoch"] and identity == context["image"],
                    "Augmentation RNG key differs from actual native image/epoch/fit")
            result = observer.originals["draw"](seed, epoch, identity)
            digest = validate_draw(result)
            context["draws"].append(digest)
            require(len(context["draws"]) == 1, "Multiple corruption draws for one dataset record")
            if observer.p1_draws is not None:
                require(observer.p1_draws.get((epoch, identity)) == digest, "V1 actual draw differs from matching P1 draw")
            return result

        def getitem(dataset, index):
            require(getattr(observer.local, "current", None) is None, "Nested dataset access")
            split = "train" if dataset.training else "validation"
            require(dataset.cell == observer.cell and dataset.seed == observer.seed and split in observer.datasets,
                    "Unregistered live dataset identity")
            epoch = dataset.epoch if dataset.training else observer.validation_pass
            require(type(epoch) is int and 1 <= epoch <= 12 and type(index) is int and 0 <= index < len(dataset.rows),
                    "Live dataset index/epoch invalid")
            current = {"split": split, "epoch": epoch, "image": dataset.rows[index]["decoded_rgb_sha256"], "draws": []}
            observer.local.current = current
            try:
                result = observer.originals["getitem"](dataset, index)
                expected = int(split == "train" and observer.cell in AUGMENTED)
                require(len(current["draws"]) == expected, "Clean validation changed or augmentation call missing")
                observer.record_call(split, epoch, index, current["draws"][0] if expected else None)
                return result
            finally:
                observer.local.current = None

        def validate(*args, **kwargs):
            observer.validation_pass += 1
            require(os.getpid() == observer.parent_pid and observer.validation_pass <= 12,
                    "Validation called outside twelve fixed opportunities")
            return observer.originals["validate"](*args, **kwargs)

        module.build_d1_panel, module.augmentation_draw, module._validate = panel, draw, validate
        module.RecordDataset.__init__, module.RecordDataset.__getitem__ = dataset_init, getitem

    def restore(self):
        if self.originals:
            module = self.module
            module.build_d1_panel, module.augmentation_draw, module._validate = (
                self.originals["init"], self.originals["draw"], self.originals["validate"])
            module.RecordDataset.__init__, module.RecordDataset.__getitem__ = self.originals["dataset_init"], self.originals["getitem"]
        for pid, (fd, count, finalizer) in self.fds.items():
            if pid == os.getpid() and finalizer.still_active():
                finalizer()

    def finish(self):
        require(self.validation_pass == 12 and (self.init is not None) == (self.cell in CELLS),
                "Initialization or twelve validation opportunities were not witnessed")
        logs = []
        for path in sorted(self.calls_dir.iterdir()):
            require(path.name.startswith("pid_") and path.suffix == ".jsonl", "Unexpected witness payload")
            with path.open("rb") as stream:
                os.fsync(stream.fileno())
                rows = sum(1 for _ in stream) - 1
            logs.append({**descriptor(path, root=self.root), "pid": int(path.stem[4:]), "rows": rows})
        summary, unused = replay_call_logs(root=self.root, cell=self.cell, fit_seed=self.seed,
                                          datasets=self.datasets, call_logs=logs)
        document = {"schema": SCHEMA, "status": "PASS", "cell": self.cell, "fit_seed": self.seed,
            "training_seal": self.seal, "initialization": self.init,
            "initialization_matches_previous_same_seed": True, "epochs_observed": 12,
            "augmentation_common_draws_verified": True, "rng_contract": RNG_CONTRACT,
            "rng_seed_derivation": "first_eight_big_endian_bytes_of_SHA256",
            "d1_p1_v1_common_draw_equality": "PASS" if self.cell == "V1" else "P1_REFERENCE_RECORDED" if self.cell == "P1" else "NOT_APPLICABLE",
            "d2_command_variant_common_draw_equality": "PASS" if self.cell == "D2_augmented" else "NOT_APPLICABLE",
            "p1_reference": self.p1, "clean_validation_verified": True,
            "complete_dataset_visitation_verified": True, "no_extra_model_construction": True,
            "observer_global_rng_calls": 0, "simulation_calls": 0,
            "datasets": self.datasets, "call_logs": logs, **summary}
        self.result = write_new(self.directory / SUMMARY_NAME, document, root=self.root)
        require(verify_summary(self.directory, cell=self.cell, fit_seed=self.seed, root=self.root) == self.result,
                "Post-publication witness descriptor differs")
        return self.result


@contextmanager
def installed_observers(module, *, cell, fit_seed, assignment_dir, training_seal, root=ROOT):
    observer = TrainingObserver(module, cell=cell, fit_seed=fit_seed, assignment_dir=assignment_dir,
                                training_seal=training_seal, root=root)
    try:
        observer.install()
        yield observer
        observer.finish()
    finally:
        observer.restore()


def verify_summary(assignment_dir, *, cell, fit_seed, root=ROOT):
    directory = path_in_root(assignment_dir, root)
    require(directory == _assignment(root, cell, fit_seed), "Witness assignment identity differs")
    spec = descriptor(directory / SUMMARY_NAME, root=root)
    value = read_bound(spec, root=root)
    require(value.get("schema") == SCHEMA and value.get("status") == "PASS" and
            value.get("cell") == cell and value.get("fit_seed") == fit_seed, "Incomplete or wrong-fit live witness")
    for flag in ("initialization_matches_previous_same_seed", "augmentation_common_draws_verified", "clean_validation_verified",
                 "complete_dataset_visitation_verified", "no_extra_model_construction"):
        require(value.get(flag) is True, "Required live witness flag failed: " + flag)
    require(value.get("epochs_observed") == 12 and value.get("observer_global_rng_calls") == 0 and
            value.get("simulation_calls") == 0 and value.get("rng_contract") == RNG_CONTRACT and
            value.get("rng_seed_derivation") == "first_eight_big_endian_bytes_of_SHA256", "Witness scope/RNG contract differs")
    require(set(value.get("training_seal", {})) == {"manifest", "audit", "stage1_validation"}, "Input seal missing")
    _verify_tree(value, root)
    replay, draws = replay_call_logs(root=root, cell=cell, fit_seed=fit_seed,
        datasets=value["datasets"], call_logs=value["call_logs"])
    require(all(value.get(key) == item for key, item in replay.items()), "Replay disagrees with summarized actual calls")
    if cell in CELLS:
        initialization = read_bound(value["initialization"], root=root)
        require(initialization.get("schema") == INIT_SCHEMA and initialization.get("status") == "PASS" and
                initialization.get("cell") == cell and initialization.get("fit_seed") == fit_seed and
                initialization.get("observed_before_first_epoch") is True and initialization.get("extra_model_constructions") == 0,
                "Pre-training initialization witness is incomplete")
        require(validate_initialization(initialization.get("initialization"), cell) == initialization.get("canonical_initialization_sha256"),
                "Actual initialization hash changed")
        require(initialization.get("required_output_classes") == {"P0": 7, "P1": 7, "V0": 2, "V1": 2}, "Required output difference changed")
        previous = initialization.get("previous_same_seed_initializations", [])
        require(len(previous) == CELLS.index(cell), "Previous same-seed initialization panel incomplete")
        for earlier_cell, bound in zip(CELLS, previous):
            earlier = read_bound(bound, root=root)
            require(earlier.get("cell") == earlier_cell and earlier.get("fit_seed") == fit_seed and
                    earlier.get("canonical_initialization_sha256") == initialization["canonical_initialization_sha256"],
                    "Earlier same-seed initialization differs")
    else:
        require(value.get("initialization") is None, "D1 witness substituted into D2")
    expected = "PASS" if cell == "V1" else "P1_REFERENCE_RECORDED" if cell == "P1" else "NOT_APPLICABLE"
    require(value.get("d1_p1_v1_common_draw_equality") == expected, "P1/V1 witness status differs")
    require(value.get("d2_command_variant_common_draw_equality") == ("PASS" if cell == "D2_augmented" else "NOT_APPLICABLE"),
            "D2 command-sharing witness status differs")
    if cell == "V1":
        prior = read_bound(value["p1_reference"], root=root)
        require(prior.get("schema") == SCHEMA and prior.get("status") == "PASS" and prior.get("cell") == "P1" and
                prior.get("fit_seed") == fit_seed and prior.get("augmentation_common_draws_sha256") == value["augmentation_common_draws_sha256"] and
                prior.get("augmentation_unique_image_epoch_keys") == value["augmentation_unique_image_epoch_keys"] and
                prior.get("dataset_counts") == value["dataset_counts"], "P1/V1 observed draw panels differ")
    else:
        require(value.get("p1_reference") is None, "Unexpected P1 reference")
    return spec
