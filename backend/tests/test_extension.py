from datetime import UTC, datetime, timedelta

import jwt
from httpx import AsyncClient

from app.core.settings import settings
from app.models.entreprise import Entreprise
from app.models.user import User


def _context_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def test_context_token_then_content_creates_note(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # AC-018, AC-019
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    context = await client.post(
        "/extension/context-token",
        json={"target_type": "entreprise", "target_id": entreprise.id},
        headers=auth_headers,
    )
    assert context.status_code == 200
    token = context.json()["token"]

    content = await client.post(
        "/extension/content",
        json={"contenu": "Page capturée", "url_source": "https://example.test/page"},
        headers=_context_headers(token),
    )
    assert content.status_code == 201
    body = content.json()
    assert body["cible_id"] == entreprise.id
    assert body["cible_type"] == "entreprise"
    assert body["origine"] == "extension"
    assert body["url_source"] == "https://example.test/page"

    notes = await client.get(f"/entreprises/{entreprise.id}/notes", headers=auth_headers)
    assert len(notes.json()) == 1


async def test_context_token_requires_ownership(
    client: AsyncClient, db, auth_headers: dict, other_headers: dict, user: User
):
    # FR-003
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    response = await client.post(
        "/extension/context-token",
        json={"target_type": "entreprise", "target_id": entreprise.id},
        headers=other_headers,
    )
    assert response.status_code == 403


async def test_content_rejects_invalid_token(client: AsyncClient):
    response = await client.post(
        "/extension/content",
        json={"contenu": "test", "url_source": "https://example.test"},
        headers=_context_headers("not-a-jwt"),
    )
    assert response.status_code == 401


async def test_content_rejects_regular_session_token(client: AsyncClient, auth_headers: dict):
    # NFR-006 : un JWT de session classique ne doit pas donner accès à cet endpoint
    response = await client.post(
        "/extension/content",
        json={"contenu": "test", "url_source": "https://example.test"},
        headers=auth_headers,
    )
    assert response.status_code == 401


async def test_content_rejects_expired_context_token(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # AC-020, EC-013
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    expired_payload = {
        "sub": str(user.id),
        "target_type": "entreprise",
        "target_id": entreprise.id,
        "nom": entreprise.nom,
        "exp": datetime.now(UTC) - timedelta(hours=1),
        "type": "extension_context",
    }
    expired_token = jwt.encode(
        expired_payload, settings.jwt_secret, algorithm=settings.jwt_algorithm
    )

    response = await client.post(
        "/extension/content",
        json={"contenu": "test", "url_source": "https://example.test"},
        headers=_context_headers(expired_token),
    )
    assert response.status_code == 401


async def test_content_rejects_non_http_url_source(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # Sécurité : url_source est affiché tel quel comme href côté frontend — un schéma
    # "javascript:" permettrait une XSS stockée si on ne le rejetait pas ici.
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    context = await client.post(
        "/extension/context-token",
        json={"target_type": "entreprise", "target_id": entreprise.id},
        headers=auth_headers,
    )
    token = context.json()["token"]

    response = await client.post(
        "/extension/content",
        json={"contenu": "test", "url_source": "javascript:alert(document.cookie)"},
        headers=_context_headers(token),
    )
    assert response.status_code == 422

    notes = await client.get(f"/entreprises/{entreprise.id}/notes", headers=auth_headers)
    assert notes.json() == []


async def test_content_rejects_when_target_deleted_since_token_issued(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-055, EC-013
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    context = await client.post(
        "/extension/context-token",
        json={"target_type": "entreprise", "target_id": entreprise.id},
        headers=auth_headers,
    )
    token = context.json()["token"]

    await client.delete(f"/entreprises/{entreprise.id}", headers=auth_headers)

    response = await client.post(
        "/extension/content",
        json={"contenu": "test", "url_source": "https://example.test"},
        headers=_context_headers(token),
    )
    assert response.status_code == 404

    # rien n'a été créé pour autant qu'on puisse vérifier (l'entreprise n'existe plus)
