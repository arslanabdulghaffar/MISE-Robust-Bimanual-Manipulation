#!/usr/bin/env python3
"""Additive D2 adapter: read-only checks by default; explicit approval for execute."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mise import reviewer_round2_d2_execution_authority_v1 as authority


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="Read-only pending preparation check (default)")
    modes.add_argument("--plan-only", action="store_true", help="Print the fixed 900-cell assignment metadata; no workers")
    modes.add_argument("--execute", action="store_true", help="Entire approved run only; no subset, retries or resume")
    modes.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--assignment-index", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--parent-pipe-fd", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        if args.plan_only:
            print(json.dumps({"purpose": "ASSIGNMENT_METADATA_ONLY", "execution_authorized": False,
                              "scope": authority.scope(), "cells": authority.queue()}))
        elif args.execute or args.worker:
            from mise import reviewer_round2_d2_execution_runtime_v1 as runtime
            if args.worker:
                runtime.worker(args.assignment_index, args.parent_pipe_fd)
            else:
                authority.require(args.assignment_index is None and args.parent_pipe_fd is None, "No scientific subset or external worker parameters")
                runtime.execute()
        else:
            print(json.dumps(authority.check_preparation(), indent=2, sort_keys=True))
        return 0
    except (PermissionError, ValueError, OSError, RuntimeError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
