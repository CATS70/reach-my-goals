from httpx import AsyncClient

from app.models.user import User


async def test_login_succeeds_with_valid_credentials(client: AsyncClient, user: User):
    # NFR-002
    response = await client.post(
        "/auth/login", json={"email": "user@example.com", "password": "password123"}
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert "refresh_token" not in body  # jamais dans le corps de la réponse (cookie httpOnly)
    assert "refresh_token" in response.cookies


async def test_login_rejects_invalid_password(client: AsyncClient, user: User):
    response = await client.post(
        "/auth/login", json={"email": "user@example.com", "password": "wrong-password"}
    )
    assert response.status_code == 401


async def test_protected_route_requires_authentication(client: AsyncClient):
    response = await client.get("/entreprises/")
    assert response.status_code == 401


async def test_refresh_issues_new_access_token(client: AsyncClient, user: User):
    login = await client.post(
        "/auth/login", json={"email": "user@example.com", "password": "password123"}
    )
    assert login.status_code == 200

    refresh = await client.post("/auth/refresh")
    assert refresh.status_code == 200
    assert "access_token" in refresh.json()


async def test_logout_invalidates_refresh_token(client: AsyncClient, auth_headers: dict):
    await client.post("/auth/login", json={"email": "user@example.com", "password": "password123"})
    logout = await client.post("/auth/logout", headers=auth_headers)
    assert logout.status_code == 204

    refresh = await client.post("/auth/refresh")
    assert refresh.status_code == 401


async def test_get_me_returns_current_user(client: AsyncClient, auth_headers: dict, user: User):
    response = await client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == user.email
    assert body["role"] == "user"
