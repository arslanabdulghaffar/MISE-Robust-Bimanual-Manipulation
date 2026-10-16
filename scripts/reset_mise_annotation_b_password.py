#!/usr/bin/env python3
"""Interactive project-lead recovery for Annotator B; never reads annotations."""
from __future__ import annotations

import argparse
from copy import deepcopy
import getpass
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import select
import signal
import socket
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request
import warnings

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from mise import annotation_ui_store as ui

LAUNCHER = ROOT / "scripts/run_mise_annotation_ui.py"


def _existing_workspace(workspace):
    path = ui._workspace_path(workspace)
    info = path.stat()
    ui._require(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o700
                and info.st_uid == os.getuid(),
                "An existing owner-only (0700) annotation workspace is required.")
    return path


def _config_bytes(workspace):
    """No creation, publication recovery, or private-directory enumeration."""
    path = ui._path(_existing_workspace(workspace) / "config.json")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        ui._require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and stat.S_IMODE(info.st_mode) == 0o600
                    and info.st_uid == os.getuid() and info.st_size <= 65536,
                    "Existing credentials must be an ordinary owner-only (0600) file.")
        raw = stream.read(65537)
        ui._require(len(raw) <= 65536, "Credential file exceeds its size limit.")
        return raw


def _validated_config(raw):
    # Deliberately bypass __init__: it loads packages and initializes directories.
    checker = object.__new__(ui.AnnotationStore)
    checker.config = ui._parse(raw)
    checker._validate_config()
    return checker.config


def _read_config(workspace):
    return _validated_config(_config_bytes(workspace))


def validate_new_password(config, password):
    ui._require(ui._valid_text(password) and 12 <= len(password) <= 1024
                and bool(password.strip()),
                "Choose a new password of 12 to 1024 characters.", ui.AnnotationError)
    for role in ("A", "B"):
        entry = config["roles"][role]
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                    bytes.fromhex(entry["salt"]), ui.PBKDF2_ROUNDS)
        ui._require(not hmac.compare_digest(actual, bytes.fromhex(entry["password_hash"])),
                    "Choose a new password different from both existing passwords.",
                    ui.AnnotationError)


def update_credentials(workspace, password):
    """Offline only. Caller must stop UI processes and exclude concurrent starts."""
    workspace = _existing_workspace(workspace)
    # Reject unsafe/missing credentials before even creating a lock file.
    _read_config(workspace)
    with ui._file_lock(workspace):
        original = _config_bytes(workspace)
        config = _validated_config(original)
        validate_new_password(config, password)
        updated = deepcopy(config)
        salt = secrets.token_bytes(32)
        updated["roles"]["B"]["salt"] = salt.hex()
        updated["roles"]["B"]["password_hash"] = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt, ui.PBKDF2_ROUNDS).hex()
        raw = ui._json_bytes(updated)
        _validated_config(raw)
        backup = workspace / (".credentials-before-b-reset-" + secrets.token_hex(16) + ".json")
        ui._atomic_write(backup, original, exclusive=True)
        ui._require(_config_bytes(workspace) == original,
                    "Credentials changed concurrently; nothing was replaced.")
        ui._atomic_write(workspace / "config.json", raw)
        ui._require(_config_bytes(workspace) == raw,
                    "Credential publication could not be verified. Keep the UI stopped.")
        return backup


def _server_metadata(pid):
    """Recognize only the unchanged annotation launcher, never arbitrary services."""
    proc = Path("/proc") / str(pid)
    if proc.stat().st_uid != os.getuid():
        raise ui.AnnotationError("The annotation process must belong to the current user.")
    args = [os.fsdecode(x) for x in (proc / "cmdline").read_bytes().split(b"\0") if x]
    cwd = (proc / "cwd").resolve(strict=True)
    script_index = 1
    while script_index < len(args) and args[script_index] in ("-u", "-B"):
        script_index += 1
    if script_index >= len(args) or (cwd / args[script_index]).resolve() != LAUNCHER:
        raise ui.AnnotationError("The process is not the expected annotation launcher.")
    parser = argparse.ArgumentParser(add_help=False, exit_on_error=False)
    parser.add_argument("--workspace", type=Path, default=ui.DEFAULT_WORKSPACE)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parsed, unknown = parser.parse_known_args(args[script_index + 1:])
    if unknown:
        raise ui.AnnotationError("Unrecognized annotation process options; stop it manually first.")
    executable = (cwd / args[0]).absolute()
    if not executable.is_file() or not os.path.samefile(executable, proc / "exe"):
        raise ui.AnnotationError("Cannot verify the annotation process interpreter path; stop the UI manually first.")
    # Preserve the venv path; resolving it would discard that environment.
    start = (proc / "stat").read_text().rsplit(")", 1)[1].split()[19]
    return {"pid": pid, "workspace": (cwd / parsed.workspace).resolve(),
            "port": parsed.port, "executable": str(executable), "start": start}


def _matching_servers(workspace):
    found = []
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            args = (proc / "cmdline").read_bytes().split(b"\0")
            if not any(Path(os.fsdecode(arg)).name == LAUNCHER.name for arg in args[1:]):
                continue
            metadata = _server_metadata(int(proc.name))
            if metadata["workspace"] == workspace:
                found.append(metadata)
        except (FileNotFoundError, ProcessLookupError):
            continue
        except PermissionError as exc:
            raise ui.AnnotationError("Cannot verify running processes; use the workspace owner.") from exc
    return found


def _reserve_port(port):
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(("127.0.0.1", port))
        listener.listen(1)
    except OSError:
        listener.close()
        raise ui.AnnotationError("The annotation port is occupied; credentials were not changed.")
    return listener


def _stop_verified_server(metadata):
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise ui.AnnotationError("Safe process handles are unavailable; stop the UI manually first.")
    fd = os.pidfd_open(metadata["pid"])
    try:
        if _server_metadata(metadata["pid"]) != metadata:
            raise ui.AnnotationError("The process changed; no stop signal was sent.")
        signal.pidfd_send_signal(fd, signal.SIGTERM)
        if not select.select([fd], [], [], 15)[0]:
            raise ui.AnnotationError("The UI has not stopped. No password change or forced kill occurred.")
    finally:
        os.close(fd)


def _owns_listener(pid, port):
    """Check socket metadata only; never open the process's file descriptors."""
    proc = Path("/proc") / str(pid)
    try:
        socket_inodes = set()
        for fd in (proc / "fd").iterdir():
            try:
                target = os.readlink(fd)
            except FileNotFoundError:
                continue
            if target.startswith("socket:[") and target.endswith("]"):
                socket_inodes.add(target[8:-1])
        expected = f"0100007F:{port:04X}"
        for line in (proc / "net/tcp").read_text().splitlines()[1:]:
            fields = line.split()
            if len(fields) > 9 and fields[1] == expected and fields[3] == "0A":
                if fields[9] in socket_inodes:
                    return True
    except (FileNotFoundError, ProcessLookupError):
        return False
    return False


def _start_server(executable, workspace, port):
    process = subprocess.Popen(
        [executable, str(LAUNCHER), "--workspace", str(workspace), "--port", str(port), "--no-browser"],
        cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True, close_fds=True)
    print(f"New annotation server PID: {process.pid}. Keep this number if startup is interrupted.")
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise ui.AnnotationError(f"Password changed, but new UI PID {process.pid} exited. Restart the annotation launcher.")
        try:
            if _owns_listener(process.pid, port):
                with client.open(f"http://127.0.0.1:{port}/", timeout=1) as response:
                    if response.status == 200 and process.poll() is None and _owns_listener(process.pid, port):
                        return process.pid
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.25)
    raise ui.AnnotationError(f"Password changed; UI PID {process.pid} has not passed readiness. "
                             "Check that process before starting another. Do not rerun recovery.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ui.DEFAULT_WORKSPACE)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 to 65535.")
    if not sys.stdin.isatty():
        parser.error("Use a private interactive terminal. Never supply passwords through arguments or pipes.")
    stopped = False
    changing = False
    updated = False
    try:
        workspace = _existing_workspace(args.workspace)
        servers = _matching_servers(workspace)
        ui._require(len(servers) <= 1 and all(s["port"] == args.port for s in servers),
                    "Multiple or differently configured UI processes exist; stop them before recovery.")
        executable = servers[0]["executable"] if servers else sys.executable
        if not servers:
            with _reserve_port(args.port):
                pass
        print("Annotator B password recovery. Both annotators must save and sign out first.")
        print("Do not start another annotation server until this command finishes.")
        print("Only B's password will change. Identities, A's password and saved annotations are preserved.")
        if input("After both humans have saved and signed out, type RESET B: ").strip() != "RESET B":
            print("Cancelled. No password or service change.")
            return 1
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass("Annotator B: choose a new password (12+ characters; hidden): ")
            repeated = getpass.getpass("Repeat the new password (hidden): ")
        ui._require(password == repeated, "Passwords did not match. Nothing changed.", ui.AnnotationError)
        validate_new_password(_read_config(workspace), password)
        # Detect changes while the human was entering the password.
        ui._require(_matching_servers(workspace) == servers,
                    "The running UI changed during the prompt. Nothing was changed; run recovery again.")
        if servers:
            print("Stopping the annotation service gracefully...")
            _stop_verified_server(servers[0])
            stopped = True
        ui._require(not _matching_servers(workspace), "Another annotation process remains; recovery stopped.")
        with _reserve_port(args.port):
            changing = True
            update_credentials(workspace, password)
            updated = True
        del password, repeated
        print("Annotator B's password was updated. A private copy of the previous credentials was retained.")
        print("Starting the annotation service...")
        pid = _start_server(executable, workspace, args.port)
        print(f"Ready: http://127.0.0.1:{args.port}/ (server PID {pid}). Sign in as Annotator B.")
        print("If using VS Code Remote-SSH, open port 8765's forwarded address (or your chosen port).")
        return 0
    except (ui.AnnotationError, OSError, argparse.ArgumentError, getpass.GetPassWarning,
            EOFError, KeyboardInterrupt) as exc:
        print(f"Recovery stopped: {exc}", file=sys.stderr)
        if updated:
            print("The new password was saved. Do not rerun recovery. If a new server PID was printed, "
                  "check it before starting another annotation server.", file=sys.stderr)
        elif changing:
            print("A credential write may have completed. The old server was not restarted. "
                  "Do not delete files or rerun setup; inspect this recovery before retrying.", file=sys.stderr)
        elif stopped:
            print("The UI is stopped; credentials were not changed. Restart the annotation launcher.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
