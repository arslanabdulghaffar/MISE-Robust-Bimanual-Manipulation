"""Local, authenticated HTTP transport for the human-only annotation workspace.

No generic file server, research execution endpoints, telemetry, or external
services. The client never chooses a response directory or an authorized role.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
import secrets
import threading
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from .annotation_ui_store import AnnotationStore, AnnotationError, ConflictError, IntegrityError

COOKIE = "mise_annotation_session"
WEB = Path(__file__).with_name("annotation_ui_web")
MAX_BODY = 65536  # Fits 4,000 Unicode rationale characters even as JSON escapes.


class HttpError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


class Sessions:
    """Single active operator on the shared computer; secrets stay in RAM."""

    def __init__(self, *, idle_seconds=1800, lifetime_seconds=43200, clock=time.monotonic):
        self.lock = threading.RLock()
        self.clock = clock
        self.idle = idle_seconds
        self.lifetime = lifetime_seconds
        self.active = None
        self.failures = []

    def get(self, request):
        token = request.cookies.get(COOKIE, "")
        now = self.clock()
        current = self.active
        if (not current or not token or len(token) > 128
                or not hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(), current["token_hash"])
                or now - current["last"] > self.idle or now - current["created"] > self.lifetime):
            raise HttpError(401, "Please sign in again. Saved drafts are retained.")
        current["last"] = now
        return current

    def login(self, role):
        token = secrets.token_urlsafe(32)
        now = self.clock()
        self.active = {"token_hash": hashlib.sha256(token.encode()).hexdigest(),
                       "role": role, "csrf": secrets.token_urlsafe(32), "created": now, "last": now}
        return token

    def rate_limit(self):
        now = self.clock()
        self.failures = [value for value in self.failures if now - value < 60]
        if len(self.failures) >= 5:
            raise HttpError(429, "Too many unsuccessful sign-ins. Wait one minute and try again.")


def _same_origin(request):
    host = request.headers.get("host", "")
    if request.url.hostname not in {"127.0.0.1", "localhost"}:
        raise HttpError(403, "Localhost access only.")
    if request.client and request.client.host not in {"127.0.0.1", "::1"}:
        raise HttpError(403, "Loopback connections only. Use SSH port forwarding.")
    origin = request.headers.get("origin")
    if origin is not None and origin != f"http://{host}":
        raise HttpError(403, "Cross-origin requests are not allowed.")
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HttpError(403, "Cross-site requests are not allowed.")


async def _body(request, fields):
    if request.headers.get("content-type", "").split(";", 1)[0] != "application/json":
        raise HttpError(415, "Send a JSON request.")
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > MAX_BODY:
            raise HttpError(413, "Request is too large.")

    def pairs(items):
        value = {}
        for key, item in items:
            if key in value:
                raise ValueError("Duplicate JSON key")
            value[key] = item
        return value

    try:
        value = json.loads(data, object_pairs_hook=pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Invalid number")))
    except (ValueError, UnicodeError, RecursionError):
        raise HttpError(400, "Invalid JSON request.") from None
    if not isinstance(value, dict) or set(value) != set(fields):
        raise HttpError(400, "Unexpected or missing request fields.")
    return value


def create_app(public_root, workspace, *, sessions=None):
    store = AnnotationStore(public_root, workspace)
    sessions = sessions or Sessions()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.annotation_store = store
    app.state.annotation_sessions = sessions

    @app.middleware("http")
    async def safety(request, call_next):
        try:
            _same_origin(request)
            if request.url.query:
                raise HttpError(400, "Query parameters are not accepted.")
            response = await call_next(request)
        except HttpError as exc:
            response = JSONResponse({"error": exc.message}, status_code=exc.status)
        response.headers.update({
            "Cache-Control": "no-store, max-age=0", "Pragma": "no-cache", "Expires": "0",
            "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer", "Cross-Origin-Resource-Policy": "same-origin",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; font-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; object-src 'none'",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        })
        return response

    @app.exception_handler(HttpError)
    async def http_error(request, exc):
        return JSONResponse({"error": exc.message}, status_code=exc.status)

    @app.exception_handler(AnnotationError)
    async def validation_error(request, exc):
        return JSONResponse({"error": str(exc)}, status_code=400)

    @app.exception_handler(ConflictError)
    async def conflict_error(request, exc):
        return JSONResponse({"error": str(exc)}, status_code=409)

    @app.exception_handler(IntegrityError)
    async def integrity_error(request, exc):
        return JSONResponse({"error": "Input or saved-file integrity check failed. Stop and contact the project lead; no success is being claimed."}, status_code=503)

    @app.exception_handler(OSError)
    async def io_error(request, exc):
        return JSONResponse({"error": "The server could not confirm durable saving. Stay on this item and contact the project lead. No save success is being claimed."}, status_code=503)

    def authorized(request, *, mutation=False):
        session = sessions.get(request)
        csrf = request.headers.get("x-csrf-token", "")
        if mutation and (not csrf.isascii() or len(csrf) > 128 or not hmac.compare_digest(csrf, session["csrf"])):
            raise HttpError(403, "Session changed or request token is invalid. Sign in again.")
        return session

    @app.get("/")
    def index():
        return Response((WEB / "index.html").read_bytes(), media_type="text/html")

    @app.get("/assets/{name}")
    def asset(name: str):
        types = {"app.js": "text/javascript", "style.css": "text/css"}
        if name not in types:
            raise HttpError(404, "Not found.")
        return Response((WEB / name).read_bytes(), media_type=types[name])

    @app.get("/api/session")
    def session(request: Request):
        with sessions.lock:
            try:
                current = authorized(request)
            except HttpError as exc:
                if exc.status == 401:
                    return {"authenticated": False}
                raise
            return {"authenticated": True, "csrf_token": current["csrf"], "state": store.state(current["role"])}

    @app.post("/api/login")
    async def login(request: Request):
        data = await _body(request, {"role", "password"})
        if data["role"] not in ("A", "B") or not isinstance(data["password"], str) or len(data["password"]) > 1024:
            raise HttpError(400, "Choose a role and enter its assigned password.")
        with sessions.lock:
            sessions.rate_limit()
            if not store.authenticate(data["role"], data["password"]):
                sessions.failures.append(sessions.clock())
                raise HttpError(401, "The role or password is incorrect.")
            own_state = store.state(data["role"])
            token = sessions.login(data["role"])
            response = JSONResponse({"authenticated": True, "csrf_token": sessions.active["csrf"], "state": own_state})
            # Loopback HTTP has no TLS: Secure cannot be set without preventing
            # the cookie from working. HttpOnly + Strict + Origin/CSRF/Host guards
            # protect this localhost-only deployment; SSH encrypts remote forwarding.
            response.set_cookie(COOKIE, token, httponly=True, samesite="strict", secure=False, path="/")
            return response

    @app.post("/api/logout")
    async def logout(request: Request):
        await _body(request, set())
        with sessions.lock:
            authorized(request, mutation=True)
            sessions.active = None
            response = JSONResponse({"ok": True})
            response.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict")
            response.headers["Clear-Site-Data"] = '"cache", "storage"'
            return response

    @app.get("/api/state")
    def state(request: Request):
        with sessions.lock:
            return store.state(authorized(request)["role"])

    @app.post("/api/save")
    async def save(request: Request):
        data = await _body(request, {"opaque_id", "fields", "revision", "complete"})
        if not isinstance(data["opaque_id"], str) or not isinstance(data["fields"], dict) or type(data["revision"]) is not int or type(data["complete"]) is not bool:
            raise HttpError(400, "Invalid save fields.")
        with sessions.lock:
            current = authorized(request, mutation=True)
            return store.save(current["role"], data["opaque_id"], data["fields"], data["revision"], complete=data["complete"])

    @app.post("/api/finish")
    async def finish(request: Request):
        data = await _body(request, {"revision", "rater_id", "independent_blinded"})
        if type(data["revision"]) is not int or not isinstance(data["rater_id"], str) or data["independent_blinded"] is not True:
            raise HttpError(400, "Confirm your registered human identity and independent, blinded annotation.")
        with sessions.lock:
            current = authorized(request, mutation=True)
            return store.finish(current["role"], data["revision"], data["rater_id"], data["independent_blinded"])

    @app.get("/api/images/{opaque_id}")
    def image(request: Request, opaque_id: str):
        with sessions.lock:
            return Response(store.image(authorized(request)["role"], opaque_id), media_type="image/png")

    @app.get("/api/completed")
    def completed(request: Request):
        with sessions.lock:
            current = authorized(request)
            raw, _receipt = store.completed(current["role"])
            return Response(raw, media_type="application/json", headers={
                "Content-Disposition": f'attachment; filename="annotator_{current["role"]}-completed-response.json"'})

    return app
