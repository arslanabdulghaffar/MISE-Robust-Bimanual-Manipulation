#!/usr/bin/env python3
"""Run the localhost-only, human-operated MISE annotation interface."""
from __future__ import annotations

import argparse
import getpass
from pathlib import Path
import shlex
import sys
import threading
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
PUBLIC = ROOT / "data/reviewer_round2_experiment_d_v1/annotations/public"
WORKSPACE = ROOT / "data/reviewer_round2_experiment_d_v1/annotations/human_responses_local"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--setup", action="store_true", help="Project lead: register two genuine humans, once")
    action.add_argument("--check-inputs", action="store_true", help="Read-only public-package integrity validation")
    action.add_argument("--verify-responses", action="store_true", help="Privately validate each completed response independently; no comparison")
    parser.add_argument("--workspace", type=Path, default=WORKSPACE, help="Private dedicated response workspace, never the source packages")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 to 65535.")
    from mise.annotation_ui_store import AnnotationStore, AnnotationError, configure, validate_public_packages
    try:
        if args.check_inputs:
            summary = validate_public_packages(PUBLIC)
            print("Public packages verified read-only. No responses or private scientific data accessed.")
            print(summary)
            return 0
        if args.setup:
            validate_public_packages(PUBLIC)
            if not sys.stdin.isatty():
                parser.error("Setup requires an interactive terminal; never pass credentials on the command line.")
            print("PROJECT LEAD SETUP — register two distinct genuine human researchers.")
            print("This records your confirmation; it cannot prove who physically uses the computer.")
            if input("Type TWO REAL HUMANS to confirm the staffing: ").strip() != "TWO REAL HUMANS":
                parser.error("No configuration created; genuine staffing confirmation is required.")
            raters = {}
            for role in ("A", "B"):
                rater_id = input(f"Annotator {role}: genuine registered rater ID: ").strip()
                password = getpass.getpass(f"Annotator {role}: distinct password (at least 12 characters): ")
                if password != getpass.getpass("Repeat password: "):
                    parser.error("Passwords did not match. No configuration created.")
                raters[role] = {"rater_id": rater_id, "password": password}
            configure(args.workspace, raters)
            print("Private configuration saved. No annotation has been started or populated.")
            command = "python scripts/run_mise_annotation_ui.py"
            if args.workspace.absolute() != WORKSPACE:
                command += " --workspace " + shlex.quote(str(args.workspace.absolute()))
            print("Now run: " + command)
            return 0
        if args.verify_responses:
            store = AnnotationStore(PUBLIC, args.workspace)
            for role in ("A", "B"):
                state = store.state(role)
                if state["completed"]:
                    _raw, receipt = store.completed(role)
                    print(f"Annotator {role}: completed v2 response PASS; SHA256 {receipt['sha256']}")
                else:
                    print(f"Annotator {role}: no completed response. Drafts are not final annotations.")
            return 0
        from mise.annotation_ui_app import create_app
        import uvicorn
        app = create_app(PUBLIC, args.workspace)
        url = f"http://127.0.0.1:{args.port}"
        print(f"MISE human annotation UI: {url}")
        print("Localhost only. Press Ctrl+C to stop; saved drafts remain. Sign out between people.")
        if not args.no_browser:
            timer = threading.Timer(1.2, lambda: webbrowser.open(url))
            timer.daemon = True
            timer.start()
        uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, access_log=False,
                    proxy_headers=False, server_header=False)
        return 0
    except (AnnotationError, OSError) as exc:
        print(f"Cannot proceed: {exc}\nIf credentials are not configured, run this command with --setup first.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
