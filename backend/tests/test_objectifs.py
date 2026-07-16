from httpx import AsyncClient

from app.models.objectif import Objectif
from app.models.user import User


async def test_create_objectif(client: AsyncClient, auth_headers: dict):
    response = await client.post("/objectifs/", json={"titre": "Objectif Q1"}, headers=auth_headers)
    assert response.status_code == 201
    assert response.json()["statut"] == "a_faire"


async def test_objectif_lists_linked_taches(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    objectif = Objectif(titre="Q1", owner_id=user.id)
    db.add(objectif)
    await db.commit()
    await db.refresh(objectif)

    await client.post(
        "/taches/", json={"titre": "T1", "objectif_id": objectif.id}, headers=auth_headers
    )
    await client.post(
        "/taches/", json={"titre": "T2", "objectif_id": objectif.id}, headers=auth_headers
    )

    response = await client.get(f"/taches/?objectif_id={objectif.id}", headers=auth_headers)
    assert len(response.json()["items"]) == 2


async def test_other_user_cannot_access_objectif(
    client: AsyncClient, db, other_headers: dict, user: User
):
    objectif = Objectif(titre="Privé", owner_id=user.id)
    db.add(objectif)
    await db.commit()
    await db.refresh(objectif)

    response = await client.get(f"/objectifs/{objectif.id}", headers=other_headers)
    assert response.status_code == 403
