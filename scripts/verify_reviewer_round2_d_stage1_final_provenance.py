#!/usr/bin/env python3
"""Verify an already complete final Stage 1; never collect, infer or analyze.

Defaults to read-only. --publish additionally requires the separately enabled
live final-test runtime. The implementation/preflight-only authority denies it.
An incomplete current final-test population fails before final-state reads.
"""
import argparse
import json

from mise.reviewer_round2_d_stage1_final_provenance import PROOF_PATH, verify_final_state


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Publish one additive proof only with live runtime authorization")
    args = parser.parse_args(argv)
    report = verify_final_state(publish=args.publish)
    # Never print private mapping contents or the underlying scientific bundle.
    print(json.dumps({key: report[key] for key in ("status", "checks", "assigned_sources", "continuation_count",
        "annotation_image_count", "staffing_status", "repository_head", "remote_head", "exact_remote_bytes_verified")}, sort_keys=True))
    return report


if __name__ == "__main__": main()
