"""Prepare blind native-RGB packages or validate returned human annotations."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mise.reviewer_round2_d_authority import authorize, write_new, sha256, repo_path, COMMISSION_ROOT
from mise.reviewer_round2_d_analysis import require
from mise.reviewer_round2_d_annotations import (blind_package, assert_safe_png, validate_public_package, validate_human_annotations)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("export", "validate"))
    parser.add_argument("--protocol", required=True)
    parser.add_argument("--mode", required=True, choices=("commissioning", "scientific"))
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--private-map")
    parser.add_argument("--first-rater")
    parser.add_argument("--second-rater")
    parser.add_argument("--adjudication")
    args = parser.parse_args()
    authority = authorize("analysis", mode=args.mode, protocol=args.protocol, output=args.output)
    def read(path):
        path = repo_path(path)
        if args.mode == "commissioning" and not path.is_relative_to(COMMISSION_ROOT):
            raise PermissionError("Commissioning annotation input must be isolated")
        return json.loads(path.read_text())
    input_document = read(args.input)
    if args.action == "export":
        require(args.private_map is not None, "Private mapping destination must be separate from public package")
        private_path, output = repo_path(args.private_map), repo_path(args.output)
        authorize("analysis", mode=args.mode, protocol=args.protocol, output=private_path)
        require(not private_path.is_relative_to(output.parent), "Private mapping must be outside annotator package directory")
        require(input_document.get("schema") == "mise.D.boundary.records.v1" and input_document.get("purpose") == authority["purpose"], "Manifest purpose/schema mismatch")
        package, mapping = blind_package(input_document["records"], secret=secrets.token_bytes(32))
        validate_public_package(package)
        # Validate all source bytes before publishing any package member.
        images = []
        for item in mapping["records"]:
            path = repo_path(item["native_image"])
            if args.mode == "commissioning" and not path.is_relative_to(COMMISSION_ROOT):
                raise PermissionError("Blind commissioning export cannot include scientific images")
            require(sha256(path) == item["native_image_sha256"], "Native image changed")
            raw = path.read_bytes(); assert_safe_png(raw)
            images.append((output.parent / "images" / (item["opaque_id"] + ".png"), raw))
        for path, raw in images:
            write_new(path, raw)
        mapping.update(purpose=authority["purpose"], protocol_sha256=authority["protocol_sha256"])
        write_new(private_path, mapping)
        published = write_new(output, package)
        write_new(output.parent / "annotation-template.json", {
            "public_package_sha256": published["sha256"], "rater_id": None,
            "rater_kind": "HUMAN", "independent_blinded": False,
            "instructions": "Each independent human returns a separate completed file. Do not share first-rater responses with the second rater. Complete attestation only when true.",
            "records": [{"opaque_id": row["opaque_id"], "category": "OBSERVABILITY_UNDETERMINED",
                         "cue": "uncertain", "target_visibility": "uncertain", "rationale": ""}
                        for row in package["records"]]})
    else:
        require(args.first_rater and args.second_rater, "Both independent rater files required")
        staffing = authority["document"].get("observability", {}).get("staffing", {})
        first, second = read(args.first_rater), read(args.second_rater)
        adjudication = read(args.adjudication) if args.adjudication else None
        package_hash = sha256(repo_path(args.input))
        for returned in (first, second, adjudication):
            if returned is not None:
                require(returned.get("public_package_sha256") == package_hash, "Returned annotations bind another image package")
        result = validate_human_annotations(input_document, first, second, adjudication, staffing=staffing)
        result.update(purpose=authority["purpose"], protocol_sha256=authority["protocol_sha256"],
                      public_package_sha256=package_hash,
                      original_annotation_files=[{"path":str(repo_path(path)),"sha256":sha256(repo_path(path))}
                        for path in (args.first_rater,args.second_rater,args.adjudication) if path])
        write_new(args.output, result)


if __name__ == "__main__":
    main()
