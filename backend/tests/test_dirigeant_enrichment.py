from unittest.mock import AsyncMock, patch

import httpx
from httpx import AsyncClient

from app.models.dirigeant import Dirigeant
from app.models.entreprise import Entreprise
from app.models.user import User


def _gouv_response(dirigeants: list[dict]) -> httpx.Response:
    """Simule une réponse de recherche-entreprises.api.gouv.fr (FR-008)."""
    return httpx.Response(
        200,
        json={"results": [{"dirigeants": dirigeants}]},
        request=httpx.Request("GET", "http://enrichment.test"),
    )


def _personne_physique(prenoms: str, nom: str, qualite: str | None = None) -> dict:
    return {
        "nom": nom,
        "prenoms": prenoms,
        "qualite": qualite,
        "type_dirigeant": "personne physique",
    }


async def test_bulk_enrichment_only_processes_entreprises_without_dirigeant(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-044
    sans_dirigeant = Entreprise(nom="Sans dirigeant", siren_siret="111111111", owner_id=user.id)
    avec_dirigeant = Entreprise(nom="Avec dirigeant", siren_siret="222222222", owner_id=user.id)
    db.add_all([sans_dirigeant, avec_dirigeant])
    await db.commit()
    await db.refresh(sans_dirigeant)
    await db.refresh(avec_dirigeant)
    db.add(Dirigeant(nom="Déjà là", entreprise_id=avec_dirigeant.id))
    await db.commit()

    fake_response = _gouv_response([_personne_physique("Jean", "Dupont", "Gérant")])
    with patch(
        "httpx.AsyncClient.get", new_callable=AsyncMock, return_value=fake_response
    ) as mock_get:
        response = await client.post("/imports/dirigeants", headers=auth_headers)

    assert response.status_code == 202
    job = response.json()
    assert job["total_entreprises"] == 1  # seule "Sans dirigeant" est concernée (FR-044)
    assert job["success_count"] == 1
    assert job["error_count"] == 0
    assert mock_get.call_count == 1  # pas d'appel pour "Avec dirigeant"

    dirigeants_avec = await client.get(
        f"/entreprises/{avec_dirigeant.id}/dirigeants", headers=auth_headers
    )
    assert len(dirigeants_avec.json()) == 1  # inchangé, aucune vérification de changement

    dirigeants_sans = await client.get(
        f"/entreprises/{sans_dirigeant.id}/dirigeants", headers=auth_headers
    )
    assert len(dirigeants_sans.json()) == 1
    assert dirigeants_sans.json()[0]["nom"] == "Jean Dupont"


async def test_bulk_enrichment_continues_after_one_entreprise_fails(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-045
    ok_entreprise = Entreprise(nom="OK", siren_siret="111111111", owner_id=user.id)
    fail_entreprise = Entreprise(nom="Fail", siren_siret="222222222", owner_id=user.id)
    db.add_all([ok_entreprise, fail_entreprise])
    await db.commit()
    await db.refresh(ok_entreprise)
    await db.refresh(fail_entreprise)

    async def side_effect(url, params=None, **kwargs):
        if params and params.get("q") == fail_entreprise.siren_siret:
            raise httpx.ConnectTimeout("timeout")
        return _gouv_response([_personne_physique("Jean", "Dupont")])

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=side_effect):
        response = await client.post("/imports/dirigeants", headers=auth_headers)

    job = response.json()
    assert job["total_entreprises"] == 2
    assert job["success_count"] == 1
    assert job["error_count"] == 1

    errors = await client.get(f"/imports/dirigeants/{job['id']}/errors", headers=auth_headers)
    body = errors.json()
    assert len(body) == 1
    assert body[0]["entreprise_nom"] == "Fail"


async def test_bulk_enrichment_only_processes_own_entreprises_for_standard_user(
    client: AsyncClient, db, auth_headers: dict, user: User, admin_user: User
):
    entreprise_user = Entreprise(nom="User Co", siren_siret="111111111", owner_id=user.id)
    entreprise_admin = Entreprise(nom="Admin Co", siren_siret="222222222", owner_id=admin_user.id)
    db.add_all([entreprise_user, entreprise_admin])
    await db.commit()

    fake_response = _gouv_response([])
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=fake_response):
        response = await client.post("/imports/dirigeants", headers=auth_headers)

    assert response.json()["total_entreprises"] == 1


async def test_bulk_enrichment_admin_processes_all_entreprises(
    client: AsyncClient, db, admin_headers: dict, user: User, admin_user: User
):
    # FR-004
    entreprise_user = Entreprise(nom="User Co", siren_siret="111111111", owner_id=user.id)
    entreprise_admin = Entreprise(nom="Admin Co", siren_siret="222222222", owner_id=admin_user.id)
    db.add_all([entreprise_user, entreprise_admin])
    await db.commit()

    fake_response = _gouv_response([])
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=fake_response):
        response = await client.post("/imports/dirigeants", headers=admin_headers)

    assert response.json()["total_entreprises"] == 2


async def test_bulk_enrichment_with_no_eligible_entreprises_completes_immediately(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # EC-010
    entreprise = Entreprise(nom="Deja", siren_siret="111111111", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    db.add(Dirigeant(nom="Jean", entreprise_id=entreprise.id))
    await db.commit()

    response = await client.post("/imports/dirigeants", headers=auth_headers)

    assert response.status_code == 202
    job = response.json()
    assert job["total_entreprises"] == 0
    assert job["status"] == "done"
    assert job["success_count"] == 0
    assert job["error_count"] == 0
