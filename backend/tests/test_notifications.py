from httpx import AsyncClient

from app.domain.enums.import_status import ImportStatus
from app.models.enrichment_job import EnrichmentJob
from app.models.import_job import ImportJob
from app.models.user import User


async def test_failed_import_job_appears_in_notifications(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # NFR-007 : un job en échec total doit apparaître comme notification active
    job = ImportJob(
        delimiter=";",
        column_mapping={},
        created_by_id=user.id,
        status=ImportStatus.FAILED,
        total_rows=10,
        success_count=0,
        error_count=10,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    response = await client.get("/notifications/", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0] == {
        "type": "import",
        "id": job.id,
        "status": "failed",
        "total": 10,
        "success_count": 0,
        "error_count": 10,
        "created_at": body[0]["created_at"],
        "finished_at": body[0]["finished_at"],
    }


async def test_partial_failure_done_job_appears_in_notifications(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # Un job "done" avec des erreurs partielles doit aussi déclencher la notification
    # (statut neutre "done" ne doit pas masquer un échec partiel, NFR-007)
    job = EnrichmentJob(
        created_by_id=user.id,
        status=ImportStatus.DONE,
        total_entreprises=5,
        success_count=3,
        error_count=2,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    response = await client.get("/notifications/", headers=auth_headers)
    body = response.json()
    assert len(body) == 1
    assert body[0]["type"] == "enrichment"
    assert body[0]["error_count"] == 2


async def test_fully_successful_job_does_not_appear_in_notifications(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    job = ImportJob(
        delimiter=";",
        column_mapping={},
        created_by_id=user.id,
        status=ImportStatus.DONE,
        total_rows=5,
        success_count=5,
        error_count=0,
    )
    db.add(job)
    await db.commit()

    response = await client.get("/notifications/", headers=auth_headers)
    assert response.json() == []


async def test_summary_counts_unacknowledged_failures(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    db.add_all(
        [
            ImportJob(
                delimiter=";",
                column_mapping={},
                created_by_id=user.id,
                status=ImportStatus.FAILED,
                total_rows=1,
                error_count=1,
            ),
            ImportJob(
                delimiter=";",
                column_mapping={},
                created_by_id=user.id,
                status=ImportStatus.DONE,
                total_rows=1,
                success_count=1,
            ),
        ]
    )
    await db.commit()

    response = await client.get("/notifications/summary", headers=auth_headers)
    assert response.json() == {"unacknowledged_count": 1}


async def test_acknowledge_removes_notification(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    job = ImportJob(
        delimiter=";",
        column_mapping={},
        created_by_id=user.id,
        status=ImportStatus.FAILED,
        total_rows=1,
        error_count=1,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    ack = await client.post(f"/notifications/import/{job.id}/acknowledge", headers=auth_headers)
    assert ack.status_code == 204

    response = await client.get("/notifications/", headers=auth_headers)
    assert response.json() == []


async def test_acknowledge_forbidden_for_non_creator(
    client: AsyncClient, db, auth_headers: dict, other_headers: dict, user: User
):
    job = ImportJob(
        delimiter=";",
        column_mapping={},
        created_by_id=user.id,
        status=ImportStatus.FAILED,
        total_rows=1,
        error_count=1,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    response = await client.post(
        f"/notifications/import/{job.id}/acknowledge", headers=other_headers
    )
    assert response.status_code == 403


async def test_acknowledge_not_found(client: AsyncClient, auth_headers: dict):
    response = await client.post("/notifications/import/999999/acknowledge", headers=auth_headers)
    assert response.status_code == 404


async def test_admin_does_not_see_other_users_failed_jobs(
    client: AsyncClient, db, admin_headers: dict, user: User
):
    # Le badge est personnel : il alerte le créateur du job, pas un Admin sur les jobs
    # des autres (à la différence de FR-004 pour la consultation des fiches).
    job = ImportJob(
        delimiter=";",
        column_mapping={},
        created_by_id=user.id,
        status=ImportStatus.FAILED,
        total_rows=1,
        error_count=1,
    )
    db.add(job)
    await db.commit()

    response = await client.get("/notifications/", headers=admin_headers)
    assert response.json() == []
