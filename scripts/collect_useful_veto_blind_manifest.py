"""Build prediction/outcome-free RGB review batches from commissioning states."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def collect(directories, output, previous=()):
    old = set()
    for path in previous:
        old.update(row["annotation_id"] for row in json.loads(path.read_text())["records"])
    records = {}
    for directory in directories:
        for path in sorted(directory.glob("seed_*_state.json")):
            # Read only already sealed pre-continuation records. Deliberately
            # never open a continuation file or a model-prediction file.
            state = json.loads(path.read_text())
            for image in (state["source_native_rgb"], state["native_rgb"]):
                annotation_id = Path(image["path"]).stem
                if annotation_id not in old:
                    records[annotation_id] = {"annotation_id": annotation_id,
                                              "boundary": state["boundary"], "image": image}
    result = {"schema": "mise.commissioning.blinded-observability-batch.v1",
              "blinding": "opaqueID, boundary and nativeRGB only; no assignment, truth, prediction or downstream outcome",
              "records": [records[key] for key in sorted(records)],
              "collector_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    with output.open("x") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({"batch": str(output), "records": len(records)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directories", nargs="+", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--previous", nargs="*", type=Path, default=[])
    args = parser.parse_args()
    collect(args.directories, args.output, args.previous)
