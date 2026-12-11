
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.middleware import rate_limit


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(rate_limit.settings, "RATE_LIMIT_REQUESTS", 2)
    monkeypatch.setattr(rate_limit.settings, "RATE_LIMIT_WINDOW_SECONDS", 10)

    application = FastAPI()
    application.add_middleware(rate_limit.RateLimitMiddleware)

    @application.get("/test")
    async def test_endpoint():
        return {"message": "success"}

    @application.get("/health")
    async def health():
        return {"status": "healthy"}

    @application.post("/telegram/webhook")
    async def telegram_webhook():
        return {"ok": True}

    return application


@pytest.fixture
def fake_clock(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(rate_limit.time, "monotonic", lambda: clock[0])
    return clock


async def make_request(app, path="/test", method="GET", ip="127.0.0.1"):
    transport = ASGITransport(
        app=app,
        client=(ip, 12345),
    )

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        return await client.request(method, path)


# 1. Requests within the configured limit should succeed.
@pytest.mark.anyio
async def test_requests_within_limit(app):
    response1 = await make_request(app)
    response2 = await make_request(app)

    assert response1.status_code == 200
    assert response2.status_code == 200


# 2. Requests exceeding the limit should return 429.
@pytest.mark.anyio
async def test_rate_limit_exceeded(app):
    await make_request(app)
    await make_request(app)

    response = await make_request(app)

    assert response.status_code == 429
    assert response.json()["detail"] == (
        "Too many requests. Please try again later."
    )
    assert "Retry-After" in response.headers


# 3. The limit should reset after the time window expires.
@pytest.mark.anyio
async def test_rate_limit_resets_after_window(app, fake_clock):
    await make_request(app)
    await make_request(app)

    blocked = await make_request(app)
    assert blocked.status_code == 429

    fake_clock[0] += 11

    response = await make_request(app)
    assert response.status_code == 200


# 4. Different IP addresses should have independent limits.
@pytest.mark.anyio
async def test_rate_limit_per_ip(app):
    await make_request(app, ip="192.168.1.1")
    await make_request(app, ip="192.168.1.1")

    blocked = await make_request(app, ip="192.168.1.1")
    allowed = await make_request(app, ip="192.168.1.2")

    assert blocked.status_code == 429
    assert allowed.status_code == 200


# 5. Health endpoint should be exempt.
@pytest.mark.anyio
async def test_health_endpoint_exempt(app):
    for _ in range(5):
        response = await make_request(app, path="/health")

    assert response.status_code == 200


# 6. Telegram webhook should be exempt.
@pytest.mark.anyio
async def test_telegram_webhook_exempt(app):
    for _ in range(5):
        response = await make_request(
            app,
            path="/telegram/webhook",
            method="POST",
        )

    assert response.status_code == 200


# 7. OPTIONS requests should bypass rate limiting.
@pytest.mark.anyio
async def test_options_request_exempt(app):
    await make_request(app)
    await make_request(app)

    response = await make_request(app, method="OPTIONS")

    assert response.status_code != 429
