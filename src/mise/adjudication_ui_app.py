"""Loopback-only HTTP interface for a distinct human adjudicator.

This server has no original-rater, scientific execution, arbitrary-file or
administrative response-edit routes. Its cookie is separate from the A/B app.
"""
from __future__ import annotations

import hashlib
import hmac
from pathlib import Path
import secrets
import threading
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

from .annotation_ui_app import HttpError, _same_origin, _body
from .adjudication_ui_store import AdjudicationStore, AnnotationError, ConflictError, IntegrityError

COOKIE = "mise_adjudication_session"
WEB = Path(__file__).with_name("adjudication_ui_web")


class Sessions:
    """One current browser operator; tokens and enrollment CSRF exist only in RAM."""

    def __init__(self, *, idle_seconds=1800, lifetime_seconds=43200, clock=time.monotonic):
        self.lock = threading.RLock()
        self.clock = clock
        self.idle = idle_seconds
        self.lifetime = lifetime_seconds
        self.active = None
        self.failures = []
        self.enrollment_csrf = secrets.token_urlsafe(32)

    def get(self, request):
        token = request.cookies.get(COOKIE, "")
        now, current = self.clock(), self.active
        if (not current or not token or not token.isascii() or len(token) > 128
                or not hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(), current["token_hash"])
                or now - current["last"] > self.idle or now - current["created"] > self.lifetime):
            raise HttpError(401, "Please sign in again. Saved drafts are retained.")
        current["last"] = now
        return current

    def login(self):
        token = secrets.token_urlsafe(32)
        now = self.clock()
        self.active = {"token_hash": hashlib.sha256(token.encode()).hexdigest(),
                       "csrf": secrets.token_urlsafe(32), "created": now, "last": now}
        return token

    def rate_limit(self):
        now = self.clock()
        self.failures = [value for value in self.failures if now - value < 60]
        if len(self.failures) >= 5:
            raise HttpError(429, "Too many unsuccessful attempts. Wait one minute and try again.")


def create_app(config, *, sessions=None):
    store = AdjudicationStore(config)
    sessions = sessions or Sessions()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.adjudication_store = store
    app.state.adjudication_sessions = sessions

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
        return JSONResponse({"error": "Package or saved-file integrity validation failed. Stop and contact the project lead; no success is claimed."}, status_code=503)

    @app.exception_handler(OSError)
    async def io_error(request, exc):
        return JSONResponse({"error": "The server could not confirm durable saving. Keep this page open and contact the project lead. No save success is claimed."}, status_code=503)

    def authorized(request, *, mutation=False):
        current = sessions.get(request)
        csrf = request.headers.get("x-csrf-token", "")
        if mutation and (not csrf.isascii() or len(csrf) > 128
                         or not hmac.compare_digest(csrf, current["csrf"])):
            raise HttpError(403, "The session changed or request token is invalid. Sign in again.")
        return current

    def signed_in(state):
        token = sessions.login()
        response = JSONResponse({"authenticated": True, "csrf_token": sessions.active["csrf"], "state": state})
        # Loopback HTTP is forwarded through private SSH. This cookie must never
        # be reused for a public/TLS deployment without a separate security review.
        response.set_cookie(COOKIE, token, httponly=True, samesite="strict", secure=False, path="/")
        return response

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
                authorized(request)
            except HttpError as exc:
                if exc.status != 401:
                    raise
                enroll = store.enrollment_required()
                result = {"authenticated": False, "enrollment_required": enroll}
                if enroll:
                    result["enrollment_csrf_token"] = sessions.enrollment_csrf
                return result
            return {"authenticated": True, "csrf_token": sessions.active["csrf"], "state": store.state()}

    @app.post("/api/enroll")
    async def enroll(request: Request):
        data = await _body(request, {"rater_id", "password", "confirm_password", "independent_blinded",
                                     "genuine_third_human", "did_not_annotate_original_assignments", "no_forbidden_materials_viewed"})
        csrf = request.headers.get("x-csrf-token", "")
        with sessions.lock:
            sessions.rate_limit()
            if not csrf.isascii() or len(csrf) > 128 or not hmac.compare_digest(csrf, sessions.enrollment_csrf):
                raise HttpError(403, "Reload the enrollment page before creating your account.")
            try:
                state = store.enroll(**data)
            except AnnotationError:
                sessions.failures.append(sessions.clock())
                raise
            sessions.enrollment_csrf = secrets.token_urlsafe(32)
            return signed_in(state)

    @app.post("/api/login")
    async def login(request: Request):
        data = await _body(request, {"password"})
        if not isinstance(data["password"], str) or len(data["password"]) > 1024:
            raise HttpError(400, "Enter your private password.")
        with sessions.lock:
            sessions.rate_limit()
            if not store.authenticate(data["password"]):
                sessions.failures.append(sessions.clock())
                raise HttpError(401, "The password is incorrect or no account has been enrolled.")
            return signed_in(store.state())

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
            authorized(request)
            return store.state()

    @app.post("/api/save")
    async def save(request: Request):
        data = await _body(request, {"opaque_id", "fields", "revision", "complete"})
        if (not isinstance(data["opaque_id"], str) or not isinstance(data["fields"], dict)
                or type(data["revision"]) is not int or type(data["complete"]) is not bool):
            raise HttpError(400, "Invalid save fields.")
        with sessions.lock:
            authorized(request, mutation=True)
            return store.save(**data)

    @app.post("/api/finish")
    async def finish(request: Request):
        data = await _body(request, {"revision", "rater_id", "independent_blinded", "attestations"})
        if type(data["revision"]) is not int or not isinstance(data["rater_id"], str) or data["independent_blinded"] is not True:
            raise HttpError(400, "Confirm your enrolled identity and independent blinded adjudication.")
        with sessions.lock:
            authorized(request, mutation=True)
            return store.finish(**data)

    @app.get("/api/images/{opaque_id}")
    def image(request: Request, opaque_id: str):
        with sessions.lock:
            authorized(request)
            return Response(store.image(opaque_id), media_type="image/png")

    @app.get("/api/completed")
    def completed(request: Request):
        with sessions.lock:
            authorized(request)
            raw, _receipt = store.completed()
            return Response(raw, media_type="application/json", headers={
                "Content-Disposition": 'attachment; filename="adjudication-completed-submission.json"'})

    return app
