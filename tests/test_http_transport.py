import pytest

from bale_mcp.http_transport import BearerAuthMiddleware


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("authorization", "expected_status"),
    [
        (None, 401),
        (b"Bearer wrong-token", 401),
        (b"Bearer test-token-with-enough-length-123456", 204),
    ],
)
async def test_mcp_endpoint_requires_bearer_token(authorization, expected_status):
    calls = []

    async def app(scope, receive, send):
        calls.append(scope["path"])
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    middleware = BearerAuthMiddleware(app, "test-token-with-enough-length-123456")
    headers = [(b"authorization", authorization)] if authorization else []
    scope = {"type": "http", "path": "/mcp", "method": "POST", "headers": headers}
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    await middleware(scope, receive, send)

    assert messages[0]["status"] == expected_status
    assert calls == (["/mcp"] if expected_status == 204 else [])


@pytest.mark.anyio
async def test_non_mcp_routes_are_not_blocked_by_bearer_middleware():
    calls = []

    async def app(scope, receive, send):
        calls.append(scope["path"])
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    middleware = BearerAuthMiddleware(app, "test-token-with-enough-length-123456")
    scope = {"type": "http", "path": "/healthz", "method": "GET", "headers": []}

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(_):
        pass

    await middleware(scope, receive, send)
    assert calls == ["/healthz"]
