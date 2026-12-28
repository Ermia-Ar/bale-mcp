"""HTTP transport helpers: bearer protection, host validation, and a platform health endpoint."""

from __future__ import annotations

import hmac
from typing import Any

from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route


class BearerAuthMiddleware:
    """Require a constant-time-checked bearer token for the MCP endpoint."""

    def __init__(self, app: Any, token: str) -> None:
        self.app = app
        self.expected = f"Bearer {token}".encode("utf-8")

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] == "http" and scope.get("path", "").rstrip("/") == "/mcp":
            headers = dict(scope.get("headers", []))
            supplied = headers.get(b"authorization", b"")
            if not hmac.compare_digest(supplied, self.expected):
                body = b'{"error":"Unauthorized"}'
                await send(
                    {
                        "type": "http.response.start",
                        "status": 401,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"content-length", str(len(body)).encode("ascii")),
                            (b"www-authenticate", b"Bearer"),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": body})
                return

        await self.app(scope, receive, send)


async def healthz(_: Request) -> JSONResponse:
    """Public liveness endpoint for container platforms; does not expose MCP tools."""
    return JSONResponse({"status": "ok"})


def create_http_app(server: Any, token: str, allowed_hosts: list[str], allowed_origins: list[str]) -> Any:
    """Build the MCP Streamable HTTP app with bearer authentication and strict host/origin validation."""
    if not allowed_hosts:
        raise ValueError("BALE_MCP_ALLOWED_HOSTS must contain the public hostname (comma-separated).")

    security = TransportSecuritySettings(
        allowed_hosts=allowed_hosts,
        allowed_origins=allowed_origins,
    )
    app = server.streamable_http_app(transport_security=security)
    app.router.routes.append(Route("/healthz", healthz, methods=["GET"]))
    app.add_middleware(BearerAuthMiddleware, token=token)
    return app
