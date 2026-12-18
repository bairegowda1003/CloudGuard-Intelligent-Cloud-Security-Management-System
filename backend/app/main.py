import json
from typing import Any
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings, settings


class AuthRequestSizeLimitMiddleware:
    """
    Pure ASGI middleware enforcing a strict request body byte limit on
    authentication routes (returning HTTP 413 before body parsing).
    Runs inside CORSMiddleware so 413 responses still carry valid CORS headers.
    """

    def __init__(self, app: Any) -> None:
        self.app = app
        self.auth_prefix = f"{settings.API_PREFIX}/auth"

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        path = str(scope.get("path", ""))
        method = str(scope.get("method", "GET")).upper()
        if not path.startswith(self.auth_prefix) or method in ("GET", "HEAD", "OPTIONS", "DELETE"):
            await self.app(scope, receive, send)
            return

        max_bytes = settings.AUTH_MAX_REQUEST_BODY_BYTES
        headers = dict(scope.get("headers") or [])
        raw_cl = headers.get(b"content-length")
        if raw_cl is not None:
            try:
                content_length = int(raw_cl.decode("latin-1").strip())
            except ValueError:
                await self._send_json_error(send, 400, "Invalid Content-Length header.")
                return
            if content_length > max_bytes:
                await self._send_json_error(
                    send,
                    413,
                    f"Authentication request payload exceeds {max_bytes} bytes limit.",
                )
                return

        # Read incoming chunks up to max_bytes + 1 so chunked / omitted Content-Length
        # payloads still return deterministic HTTP 413 before FastAPI body parsing.
        buffered = bytearray()
        while True:
            message = await receive()
            msg_type = message.get("type")
            if msg_type == "http.request":
                chunk = message.get("body") or b""
                buffered.extend(chunk)
                if len(buffered) > max_bytes:
                    await self._send_json_error(
                        send,
                        413,
                        f"Authentication request payload exceeds {max_bytes} bytes limit.",
                    )
                    return
                if not message.get("more_body", False):
                    break
            elif msg_type == "http.disconnect":
                break

        sent_body = False

        async def replay_receive() -> dict[str, Any]:
            nonlocal sent_body
            if not sent_body:
                sent_body = True
                return {"type": "http.request", "body": bytes(buffered), "more_body": False}
            return {"type": "http.disconnect"}

        await self.app(scope, replay_receive, send)

    @staticmethod
    async def _send_json_error(send: Any, status_code: int, detail: str) -> None:
        body = json.dumps({"detail": detail}).encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status_code,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode("latin-1")),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body, "more_body": False})


class SecurityHeadersMiddleware:
    """
    Pure ASGI middleware adding defensive HTTP security headers to every
    API response and disabling response caching on /api/auth/* routes.
    """

    def __init__(self, app: Any) -> None:
        self.app = app
        self.auth_prefix = f"{settings.API_PREFIX}/auth"

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        path = str(scope.get("path", ""))
        is_auth_route = path.startswith(self.auth_prefix)

        async def send_with_security_headers(message: dict[str, Any]) -> None:
            if message.get("type") == "http.response.start":
                raw_headers = list(message.get("headers") or [])
                existing_names = {k.lower() for k, _ in raw_headers}

                def _set_if_missing(name: bytes, value: bytes) -> None:
                    if name.lower() not in existing_names:
                        raw_headers.append((name, value))
                        existing_names.add(name.lower())

                _set_if_missing(b"x-content-type-options", b"nosniff")
                _set_if_missing(b"x-frame-options", b"DENY")
                _set_if_missing(b"referrer-policy", b"strict-origin-when-cross-origin")
                _set_if_missing(
                    b"permissions-policy",
                    b"camera=(), microphone=(), geolocation=(), payment=(), usb=()",
                )
                if is_auth_route:
                    raw_headers = [
                        (k, v)
                        for k, v in raw_headers
                        if k.lower() not in (b"cache-control", b"pragma")
                    ]
                    raw_headers.append((b"cache-control", b"no-store"))
                    raw_headers.append((b"pragma", b"no-cache"))

                message = {**message, "headers": raw_headers}

            await send(message)

        await self.app(scope, receive, send_with_security_headers)


def create_application(app_settings: Settings | None = None) -> FastAPI:
    cfg = app_settings or settings
    docs_url = f"{cfg.API_PREFIX}/docs" if cfg.ENABLE_API_DOCS else None
    openapi_url = f"{cfg.API_PREFIX}/openapi.json" if cfg.ENABLE_API_DOCS else None
    app = FastAPI(
        title=cfg.PROJECT_NAME,
        version=cfg.VERSION,
        description=(
            "CloudGuard v1.0 Backend API (LOCAL_SIMULATION mode). "
            "Serves simulated cloud posture, assessment, compliance, remediation, "
            "monitoring, and audit data from SQLite without live cloud connections."
        ),
        docs_url=docs_url,
        openapi_url=openapi_url,
    )

    # Registration order (inner -> outer): AuthRequestSizeLimit -> CORS -> SecurityHeaders
    app.add_middleware(AuthRequestSizeLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=cfg.CORS_ALLOW_METHODS,
        allow_headers=cfg.CORS_ALLOW_HEADERS,
    )
    app.add_middleware(SecurityHeadersMiddleware)

    app.include_router(api_router, prefix=cfg.API_PREFIX)
    return app


app = create_application()
