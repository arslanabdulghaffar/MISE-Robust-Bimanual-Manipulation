#!/usr/bin/env python3
"""Serve only the reviewed blinded adjudication on loopback, with private saving."""
from __future__ import annotations

import argparse
import fcntl
import os
from pathlib import Path
import stat
import sys
import threading
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
DEFAULT_CONFIG = Path('/root/project/.mise-adjudication-ui-v1/runtime.json')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-config', type=Path, default=DEFAULT_CONFIG)
    parser.add_argument('--port', type=int, default=8766)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535 or args.port == 8765:
        parser.error('Choose a separate local port from 1024 to 65535; 8765 belongs to the original annotation service.')

    from mise.adjudication_ui_store import read_runtime_config
    from mise.adjudication_ui_app import create_app
    from mise.annotation_ui_store import AnnotationError
    import uvicorn

    lock_fd = None
    try:
        config = read_runtime_config(args.runtime_config)
        parent = args.runtime_config.absolute().parent
        info = parent.stat()
        if parent.is_symlink() or not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700 or info.st_uid != os.getuid():
            raise ValueError('The launch configuration must be in its owner-private runtime directory.')
        lock_fd = os.open(parent / 'server.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        info = os.fstat(lock_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600 or info.st_uid != os.getuid():
            raise ValueError('The private server lock is invalid.')
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print('The adjudication server is already running for this runtime. No second server was started.', file=sys.stderr)
            return 1

        app = create_app(config)
        url = f'http://127.0.0.1:{args.port}'
        print(f'MISE independent third-researcher adjudication: {url}', flush=True)
        print('Only the reviewed disputed images are available. The researcher creates their own private login in the browser.', flush=True)
        print('Saved drafts and completed submissions stay on the server. No scientific freeze or experiment is authorized.', flush=True)
        remote = bool(os.environ.get('SSH_CONNECTION') or os.environ.get('SSH_TTY') or not os.environ.get('DISPLAY'))
        if remote:
            print(f'On Windows, forward port {args.port} through the existing private VS Code/SSH connection, then use its Forwarded Address.', flush=True)
            print('Keep the owner connection open and account locked; use a separate standard Windows account for unattended adjudication.', flush=True)
        elif not args.no_browser:
            timer = threading.Timer(1.2, lambda: webbrowser.open(url))
            timer.daemon = True
            timer.start()
        uvicorn.run(app, host='127.0.0.1', port=args.port, workers=1,
                    access_log=False, proxy_headers=False, server_header=False)
        return 0
    except (AnnotationError, ValueError, OSError) as exc:
        print(f'Adjudication server could not start safely: {exc}', file=sys.stderr)
        return 1
    finally:
        if lock_fd is not None:
            os.close(lock_fd)


if __name__ == '__main__':
    raise SystemExit(main())
