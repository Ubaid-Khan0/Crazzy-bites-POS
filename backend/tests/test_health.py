from httpx import ASGITransport, AsyncClient

from app.main import app


async def test_liveness_returns_allowlisted_service_data() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "crazzy-bites-api"}


async def test_openapi_exposes_phase_three_owner_auth_routes() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/openapi.json")

    paths = response.json()["paths"]
    assert set(paths) == {
        "/api/v1/health/live",
        "/api/v1/health/ready",
        "/api/v1/owner/auth/login",
        "/api/v1/owner/auth/verify",
        "/api/v1/owner/auth/me",
        "/api/v1/owner/auth/logout",
        "/api/v1/menu",
        "/api/v1/cart/session",
        "/api/v1/cart",
        "/api/v1/cart/items",
        "/api/v1/cart/items/{item_id}",
        "/api/v1/checkout/options",
        "/api/v1/orders",
        "/api/v1/orders/track",
        "/api/v1/owner/dashboard/summary",
        "/api/v1/owner/orders",
        "/api/v1/owner/orders/{order_id}",
        "/api/v1/owner/orders/{order_id}/status",
        "/api/v1/owner/menu",
        "/api/v1/owner/menu/categories",
        "/api/v1/owner/menu/categories/{category_id}",
        "/api/v1/owner/menu/products",
        "/api/v1/owner/menu/products/{product_id}",
        "/api/v1/owner/menu/modifier-groups",
        "/api/v1/owner/menu/modifier-groups/{group_id}",
        "/api/v1/owner/menu/products/{product_id}/images",
        "/api/v1/menu/images/{image_id}",
        "/api/v1/owner/auth/reauthenticate",
        "/api/v1/owner/payments",
        "/api/v1/owner/payments/{payment_id}",
        "/api/v1/owner/payments/{payment_id}/proof",
        "/api/v1/owner/settings/operations",
        "/api/v1/owner/settings/delivery-zones",
        "/api/v1/owner/settings/delivery-zones/{zone_id}",
        "/api/v1/owner/settings/operating-hours",
    }
