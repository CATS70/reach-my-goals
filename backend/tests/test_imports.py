import json
from contextlib import asynccontextmanager
from unittest.mock import MagicMock, patch

from httpx import AsyncClient

from app.domain.enums.import_status import ImportStatus
from app.models.entreprise import Entreprise
from app.models.import_job import ImportJob
from app.models.user import User
from app.services import csv_import_service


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


async def test_background_import_marks_job_failed_on_unexpected_exception(db, user: User):
    # NFR-007 : une exception inattendue pendant le traitement de fond ne doit jamais
    # laisser le job bloqué en "processing" indéfiniment (statut neutre masquant un
    # échec total) — il doit atteindre l'état terminal "failed".
    job = ImportJob(delimiter=";", column_mapping={"a": "nom"}, created_by_id=user.id)
    db.add(job)
    await db.commit()
    await db.refresh(job)

    @asynccontextmanager
    async def fake_session_factory():
        yield db

    with (
        patch("app.services.csv_import_service.async_session_factory", fake_session_factory),
        patch(
            "app.services.csv_import_service.parse_csv_rows",
            side_effect=RuntimeError("panne inattendue"),
        ),
    ):
        await csv_import_service._process_import_in_background(
            job.id, MagicMock(), {"a": "nom"}, ";", user.id
        )

    await db.refresh(job)
    assert job.status == ImportStatus.FAILED
    assert job.finished_at is not None
