import json

from httpx import AsyncClient

from app.models.entreprise import Entreprise
from app.models.user import User


def _csv_bytes(content: str) -> bytes:
    return content.encode("utf-8")


async def test_import_rejects_duplicate_siren(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # AC-009
    existing = Entreprise(nom="Existing", siren_siret="111111111", owner_id=user.id)
    db.add(existing)
    await db.commit()

    csv_content = "nom;siren\nNouvelle;222222222\nDoublon;111111111\n"
    response = await client.post(
        "/imports/entreprises",
        headers=auth_headers,
        files={"file": ("import.csv", _csv_bytes(csv_content), "text/csv")},
        data={"mapping": json.dumps({"nom": "nom", "siren": "siren_siret"}), "delimiter": ";"},
    )
    assert response.status_code == 202
    job = response.json()
    assert job["success_count"] == 1
    assert job["error_count"] == 1

    errors = await client.get(f"/imports/entreprises/{job['id']}/errors", headers=auth_headers)
    assert "doublon" in errors.json()[0]["reason"]


async def test_import_rejects_invalid_siren_row(client: AsyncClient, auth_headers: dict):
    # EC-004
    csv_content = "nom;siren\nMauvaise;abc\n"
    response = await client.post(
        "/imports/entreprises",
        headers=auth_headers,
        files={"file": ("import.csv", _csv_bytes(csv_content), "text/csv")},
        data={"mapping": json.dumps({"nom": "nom", "siren": "siren_siret"}), "delimiter": ";"},
    )
    job = response.json()
    assert job["error_count"] == 1
    assert job["success_count"] == 0


async def test_imported_entreprise_owned_by_importing_user(
    client: AsyncClient, auth_headers: dict, user: User
):
    # FR-033
    csv_content = "nom;siren\nNouvelle;333333333\n"
    response = await client.post(
        "/imports/entreprises",
        headers=auth_headers,
        files={"file": ("import.csv", _csv_bytes(csv_content), "text/csv")},
        data={"mapping": json.dumps({"nom": "nom", "siren": "siren_siret"}), "delimiter": ";"},
    )
    assert response.json()["success_count"] == 1

    entreprises = await client.get("/entreprises/", headers=auth_headers)
    assert entreprises.json()["items"][0]["owner_id"] == user.id


async def test_modele_import_is_reusable_across_users(
    client: AsyncClient, auth_headers: dict, admin_headers: dict
):
    # AC-010, FR-028, FR-030
    create = await client.post(
        "/imports/modeles",
        json={"nom": "Export standard", "mapping_colonnes": {"nom": "nom", "siren": "siren_siret"}},
        headers=auth_headers,
    )
    assert create.status_code == 201

    listed = await client.get("/imports/modeles", headers=admin_headers)
    assert any(m["nom"] == "Export standard" for m in listed.json())
