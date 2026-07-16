from httpx import AsyncClient

from app.models.entreprise import Entreprise
from app.models.user import User


async def test_admin_creates_user_account(client: AsyncClient, admin_headers: dict):
    # AC-001
    response = await client.post(
        "/admin/users/",
        json={"email": "new@example.com", "name": "New", "password": "password123", "role": "user"},
        headers=admin_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new@example.com"
    assert "password" not in body

    login = await client.post(
        "/auth/login", json={"email": "new@example.com", "password": "password123"}
    )
    assert login.status_code == 200


async def test_standard_user_cannot_create_account(client: AsyncClient, auth_headers: dict):
    # EC-003
    response = await client.post(
        "/admin/users/",
        json={"email": "x@example.com", "name": "X", "password": "password123"},
        headers=auth_headers,
    )
    assert response.status_code == 403


async def test_create_user_duplicate_email_conflicts(
    client: AsyncClient, admin_headers: dict, user: User
):
    response = await client.post(
        "/admin/users/",
        json={"email": user.email, "name": "Dup", "password": "password123"},
        headers=admin_headers,
    )
    assert response.status_code == 409


async def test_admin_transfers_ownership_of_selected_entities(
    client: AsyncClient, db, admin_headers: dict, user: User, other_user: User
):
    # AC-003
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    response = await client.post(
        f"/admin/users/{user.id}/transfer",
        json={"target_user_id": other_user.id, "entreprise_ids": [entreprise.id]},
        headers=admin_headers,
    )
    assert response.status_code == 204

    await db.refresh(entreprise)
    assert entreprise.owner_id == other_user.id


async def test_transfer_leaves_unselected_entities_untouched(
    client: AsyncClient, db, admin_headers: dict, user: User, other_user: User
):
    # EC-006
    e1 = Entreprise(nom="A", siren_siret="111111111", owner_id=user.id)
    e2 = Entreprise(nom="B", siren_siret="222222222", owner_id=user.id)
    db.add_all([e1, e2])
    await db.commit()
    await db.refresh(e1)
    await db.refresh(e2)

    response = await client.post(
        f"/admin/users/{user.id}/transfer",
        json={"target_user_id": other_user.id, "entreprise_ids": [e1.id]},
        headers=admin_headers,
    )
    assert response.status_code == 204

    await db.refresh(e1)
    await db.refresh(e2)
    assert e1.owner_id == other_user.id
    assert e2.owner_id == user.id
