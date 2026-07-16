import csv
import io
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


def _personne_morale(
    denomination: str, qualite: str | None = None, siren: str | None = None
) -> dict:
    return {
        "denomination": denomination,
        "qualite": qualite,
        "siren": siren,
        "type_dirigeant": "personne morale",
    }


async def test_create_entreprise_succeeds(client: AsyncClient, auth_headers: dict):
    response = await client.post(
        "/entreprises/",
        json={"nom": "Acme SARL", "siren_siret": "123456789"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["siren_siret"] == "123456789"


async def test_create_entreprise_with_telephone_and_site_web(
    client: AsyncClient, auth_headers: dict
):
    # FR-062, FR-063
    response = await client.post(
        "/entreprises/",
        json={
            "nom": "Acme SARL",
            "siren_siret": "123456789",
            "telephone": "0102030405",
            "site_web": "https://acme.example.com",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["telephone"] == "0102030405"
    assert body["site_web"] == "https://acme.example.com"


async def test_list_entreprises_filters_by_search_query(client: AsyncClient, auth_headers: dict):
    # AC-011
    await client.post(
        "/entreprises/", json={"nom": "Acme SARL", "siren_siret": "123456789"}, headers=auth_headers
    )
    await client.post(
        "/entreprises/",
        json={"nom": "Globex Inc", "siren_siret": "987654321"},
        headers=auth_headers,
    )

    response = await client.get("/entreprises/?q=acme", headers=auth_headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["nom"] == "Acme SARL"


async def test_list_entreprises_filters_by_tranche_effectif_vide(
    client: AsyncClient, auth_headers: dict
):
    # FR-039
    await client.post(
        "/entreprises/",
        json={"nom": "Sans tranche", "siren_siret": "111111111"},
        headers=auth_headers,
    )
    await client.post(
        "/entreprises/",
        json={
            "nom": "Avec tranche",
            "siren_siret": "222222222",
            "tranche_effectif": "10 à 19 salariés",
        },
        headers=auth_headers,
    )

    response = await client.get(
        "/entreprises/?tranche_effectif_vide=true", headers=auth_headers
    )
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["nom"] == "Sans tranche"


async def test_list_entreprises_filters_by_activite_vide(client: AsyncClient, auth_headers: dict):
    # FR-039
    await client.post(
        "/entreprises/",
        json={"nom": "Sans activité", "siren_siret": "333333333"},
        headers=auth_headers,
    )
    await client.post(
        "/entreprises/",
        json={"nom": "Avec activité", "siren_siret": "444444444", "activite": "Conseil"},
        headers=auth_headers,
    )

    response = await client.get("/entreprises/?activite_vide=true", headers=auth_headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["nom"] == "Sans activité"


async def test_create_entreprise_rejects_invalid_siren(client: AsyncClient, auth_headers: dict):
    # EC-001
    response = await client.post(
        "/entreprises/", json={"nom": "Bad", "siren_siret": "abc"}, headers=auth_headers
    )
    assert response.status_code == 422


async def test_owner_can_access_own_entreprise(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    response = await client.get(f"/entreprises/{entreprise.id}", headers=auth_headers)
    assert response.status_code == 200


async def test_other_user_cannot_access_entreprise(
    client: AsyncClient, db, other_headers: dict, user: User
):
    # AC-002
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    response = await client.get(f"/entreprises/{entreprise.id}", headers=other_headers)
    assert response.status_code == 403


async def test_admin_can_access_any_entreprise(
    client: AsyncClient, db, admin_headers: dict, user: User
):
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    response = await client.get(f"/entreprises/{entreprise.id}", headers=admin_headers)
    assert response.status_code == 200


async def test_create_dirigeant_manually(client: AsyncClient, db, auth_headers: dict, user: User):
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    response = await client.post(
        f"/entreprises/{entreprise.id}/dirigeants",
        json={"nom": "Jean Dupont", "telephone": "0600000000", "email": "jean@example.com"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["nom"] == "Jean Dupont"


async def test_refresh_dirigeants_creates_new_dirigeants_on_success(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # AC-004, NFR-003
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    fake_response = _gouv_response([_personne_physique("Jean", "Dupont", "Gérant")])
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=fake_response):
        response = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["nom"] == "Jean Dupont"


async def test_refresh_dirigeants_ignores_personne_morale(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # L'API réelle retourne aussi des sociétés dirigeantes (holdings, commissaires aux
    # comptes...) sans nom/prénom : le modèle Dirigeant ne représentant que des
    # personnes, elles sont ignorées.
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    fake_response = _gouv_response(
        [
            _personne_physique("Jean", "Dupont", "Gérant"),
            _personne_morale("HOLDING ACME", "Président de SAS"),
        ]
    )
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=fake_response):
        response = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["nom"] == "Jean Dupont"


async def test_refresh_dirigeants_resolves_personne_morale_with_asterisk(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-048, FR-049, AC-017
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    holding_siren = "999999999"

    async def side_effect(url, params=None, **kwargs):
        if params and params.get("q") == holding_siren:
            return _gouv_response([_personne_physique("Bernard", "Blachere", "Président")])
        return _gouv_response(
            [_personne_morale("HOLDING ACME", "Président de SAS", siren=holding_siren)]
        )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=side_effect):
        response = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["nom"] == "Bernard Blachere*"


async def test_refresh_dirigeants_resolves_multiple_personne_morale_dirigeants(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # 2 sociétés dirigeantes distinctes : la récursion doit porter sur chacune d'elles
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    holding_a, holding_b = "999999991", "999999992"

    async def side_effect(url, params=None, **kwargs):
        q = params.get("q") if params else None
        if q == holding_a:
            return _gouv_response([_personne_physique("Alice", "A", "Gérant")])
        if q == holding_b:
            return _gouv_response([_personne_physique("Bob", "B", "Gérant")])
        return _gouv_response(
            [
                _personne_morale("HOLDING A", "Président de SAS", siren=holding_a),
                _personne_morale("HOLDING B", "Directeur Général", siren=holding_b),
            ]
        )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=side_effect):
        response = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert response.status_code == 200
    noms = {d["nom"] for d in response.json()}
    assert noms == {"Alice A*", "Bob B*"}


async def test_refresh_dirigeants_gives_up_when_personne_morale_recursion_finds_none(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # EC-012 : la personne morale dirigeante n'a elle-même que des dirigeants personne
    # morale (aucune personne physique trouvée) → abandon de cette branche, sans erreur
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    holding_siren = "999999999"

    async def side_effect(url, params=None, **kwargs):
        if params and params.get("q") == holding_siren:
            return _gouv_response(
                [_personne_morale("AUTRE HOLDING", "Président", siren="888888888")]
            )
        return _gouv_response(
            [_personne_morale("HOLDING ACME", "Président de SAS", siren=holding_siren)]
        )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=side_effect):
        response = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert response.status_code == 200
    assert response.json() == []


async def test_refresh_dirigeants_excludes_commissaire_aux_comptes_from_recursion(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    cac_siren = "999999999"
    queried_sirens: list[str | None] = []

    async def side_effect(url, params=None, **kwargs):
        queried_sirens.append(params.get("q") if params else None)
        return _gouv_response(
            [
                _personne_morale(
                    "CABINET AUDIT", "Commissaire aux comptes titulaire", siren=cac_siren
                )
            ]
        )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=side_effect):
        response = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert response.status_code == 200
    assert response.json() == []
    assert cac_siren not in queried_sirens


async def test_refresh_dirigeants_creates_all_dirigeants_from_single_response(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-008, FR-009 : l'entreprise peut avoir plusieurs dirigeants renvoyés en un seul appel
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    fake_response = _gouv_response(
        [
            _personne_physique("Jean", "Dupont", "Gérant"),
            _personne_physique("Marie", "Martin", "Directrice"),
            _personne_physique("Paul", "Durand", "Associé"),
        ]
    )
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=fake_response):
        response = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert response.status_code == 200
    body = response.json()
    noms = {d["nom"] for d in body}
    assert len(body) == 3
    assert noms == {"Jean Dupont", "Marie Martin", "Paul Durand"}

    all_dirigeants = await client.get(
        f"/entreprises/{entreprise.id}/dirigeants", headers=auth_headers
    )
    assert len(all_dirigeants.json()) == 3


async def test_refresh_dirigeants_does_not_create_duplicates(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # EC-002
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    fake_response = _gouv_response([_personne_physique("Jean", "Dupont", "Gérant")])
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock, return_value=fake_response):
        first = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )
        second = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert first.status_code == 200
    assert len(first.json()) == 1  # dirigeant créé au premier appel
    assert second.status_code == 200
    assert len(second.json()) == 0  # aucun doublon créé au second appel

    all_dirigeants = await client.get(
        f"/entreprises/{entreprise.id}/dirigeants", headers=auth_headers
    )
    assert len(all_dirigeants.json()) == 1  # un seul dirigeant au total


async def test_refresh_dirigeants_returns_502_after_persistent_failure(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # AC-005
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    with patch(
        "httpx.AsyncClient.get", new_callable=AsyncMock, side_effect=httpx.ConnectTimeout("timeout")
    ):
        response = await client.post(
            f"/entreprises/{entreprise.id}/refresh-dirigeants", headers=auth_headers
        )

    assert response.status_code == 502
    dirigeants = await client.get(f"/entreprises/{entreprise.id}/dirigeants", headers=auth_headers)
    assert dirigeants.json() == []


def _parse_csv(text: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(text), delimiter=";"))


async def test_export_entreprises_csv_includes_all_matching_rows_across_pages(
    client: AsyncClient, auth_headers: dict
):
    # FR-042 : l'export porte sur toute la liste, pas seulement une page (taille de page = 20)
    for i in range(25):
        await client.post(
            "/entreprises/",
            json={"nom": f"Entreprise {i:02d}", "siren_siret": str(100000000 + i)},
            headers=auth_headers,
        )

    response = await client.get("/entreprises/export", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]

    rows = _parse_csv(response.text)
    assert len(rows) == 25


async def test_export_entreprises_csv_includes_telephone_and_site_web(
    client: AsyncClient, auth_headers: dict
):
    # FR-064
    await client.post(
        "/entreprises/",
        json={
            "nom": "Acme SARL",
            "siren_siret": "123456789",
            "telephone": "0102030405",
            "site_web": "https://acme.example.com",
        },
        headers=auth_headers,
    )

    response = await client.get("/entreprises/export", headers=auth_headers)
    rows = _parse_csv(response.text)
    assert rows[0]["telephone"] == "0102030405"
    assert rows[0]["site_web"] == "https://acme.example.com"


async def test_export_entreprises_csv_joins_multiple_dirigeants_with_comma(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-043
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    db.add_all(
        [
            Dirigeant(nom="Jean Dupont", fonction="Gérant", entreprise_id=entreprise.id),
            Dirigeant(nom="Marie Martin", fonction=None, entreprise_id=entreprise.id),
        ]
    )
    await db.commit()

    response = await client.get("/entreprises/export", headers=auth_headers)
    rows = _parse_csv(response.text)
    assert len(rows) == 1
    assert rows[0]["dirigeants"] == "Jean Dupont (Gérant), Marie Martin"


async def test_export_entreprises_csv_respects_active_filter(
    client: AsyncClient, auth_headers: dict
):
    # FR-042, AC-014
    await client.post(
        "/entreprises/",
        json={"nom": "Acme SARL", "siren_siret": "111111111"},
        headers=auth_headers,
    )
    await client.post(
        "/entreprises/",
        json={"nom": "Globex Inc", "siren_siret": "222222222"},
        headers=auth_headers,
    )

    response = await client.get("/entreprises/export?q=acme", headers=auth_headers)
    rows = _parse_csv(response.text)
    assert len(rows) == 1
    assert rows[0]["nom"] == "Acme SARL"


async def test_export_entreprises_csv_only_includes_own_for_standard_user(
    client: AsyncClient, auth_headers: dict, admin_headers: dict
):
    await client.post(
        "/entreprises/", json={"nom": "Admin Co", "siren_siret": "111111111"}, headers=admin_headers
    )
    await client.post(
        "/entreprises/", json={"nom": "User Co", "siren_siret": "222222222"}, headers=auth_headers
    )

    response = await client.get("/entreprises/export", headers=auth_headers)
    rows = _parse_csv(response.text)
    assert len(rows) == 1
    assert rows[0]["nom"] == "User Co"


async def test_export_entreprises_csv_admin_sees_all(
    client: AsyncClient, auth_headers: dict, admin_headers: dict
):
    # FR-004
    await client.post(
        "/entreprises/", json={"nom": "Admin Co", "siren_siret": "111111111"}, headers=admin_headers
    )
    await client.post(
        "/entreprises/", json={"nom": "User Co", "siren_siret": "222222222"}, headers=auth_headers
    )

    response = await client.get("/entreprises/export", headers=admin_headers)
    rows = _parse_csv(response.text)
    assert len(rows) == 2


async def test_export_dirigeants_complete_includes_all_fields(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-047
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    db.add(
        Dirigeant(
            nom="Jean Dupont",
            fonction="Gérant",
            telephone="0600000000",
            email="jean@example.com",
            entreprise_id=entreprise.id,
        )
    )
    await db.commit()

    response = await client.get("/entreprises/export-dirigeants", headers=auth_headers)
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    rows = _parse_csv(response.text)
    assert len(rows) == 1
    assert rows[0] == {
        "entreprise": "Acme",
        "nom": "Jean Dupont",
        "fonction": "Gérant",
        "telephone": "0600000000",
        "email": "jean@example.com",
    }


async def test_export_dirigeants_minimal_only_has_nom_and_entreprise(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-047
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    db.add(Dirigeant(nom="Jean Dupont", fonction="Gérant", entreprise_id=entreprise.id))
    await db.commit()

    response = await client.get(
        "/entreprises/export-dirigeants?complete=false", headers=auth_headers
    )
    rows = _parse_csv(response.text)
    assert len(rows) == 1
    assert rows[0] == {"nom": "Jean Dupont", "entreprise": "Acme"}


async def test_export_dirigeants_skips_entreprises_without_dirigeant(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # EC-011
    avec = Entreprise(nom="Avec dirigeant", siren_siret="111111111", owner_id=user.id)
    sans = Entreprise(nom="Sans dirigeant", siren_siret="222222222", owner_id=user.id)
    db.add_all([avec, sans])
    await db.commit()
    await db.refresh(avec)
    db.add(Dirigeant(nom="Jean Dupont", entreprise_id=avec.id))
    await db.commit()

    response = await client.get("/entreprises/export-dirigeants", headers=auth_headers)
    rows = _parse_csv(response.text)
    assert len(rows) == 1
    assert rows[0]["entreprise"] == "Avec dirigeant"


async def test_export_dirigeants_respects_active_filter(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-047, cohérent avec FR-042/AC-014
    acme = Entreprise(nom="Acme SARL", siren_siret="111111111", owner_id=user.id)
    globex = Entreprise(nom="Globex Inc", siren_siret="222222222", owner_id=user.id)
    db.add_all([acme, globex])
    await db.commit()
    await db.refresh(acme)
    await db.refresh(globex)
    db.add_all(
        [
            Dirigeant(nom="Jean Dupont", entreprise_id=acme.id),
            Dirigeant(nom="Marie Martin", entreprise_id=globex.id),
        ]
    )
    await db.commit()

    response = await client.get("/entreprises/export-dirigeants?q=acme", headers=auth_headers)
    rows = _parse_csv(response.text)
    assert len(rows) == 1
    assert rows[0]["entreprise"] == "Acme SARL"


async def test_export_dirigeants_only_includes_own_for_standard_user(
    client: AsyncClient, db, auth_headers: dict, admin_headers: dict, user: User, admin_user: User
):
    entreprise_user = Entreprise(nom="User Co", siren_siret="111111111", owner_id=user.id)
    entreprise_admin = Entreprise(nom="Admin Co", siren_siret="222222222", owner_id=admin_user.id)
    db.add_all([entreprise_user, entreprise_admin])
    await db.commit()
    await db.refresh(entreprise_user)
    await db.refresh(entreprise_admin)
    db.add_all(
        [
            Dirigeant(nom="Dirigeant User", entreprise_id=entreprise_user.id),
            Dirigeant(nom="Dirigeant Admin", entreprise_id=entreprise_admin.id),
        ]
    )
    await db.commit()

    response = await client.get("/entreprises/export-dirigeants", headers=auth_headers)
    rows = _parse_csv(response.text)
    assert len(rows) == 1
    assert rows[0]["entreprise"] == "User Co"
