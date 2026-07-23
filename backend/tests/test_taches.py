from httpx import AsyncClient

from app.models.entreprise import Entreprise
from app.models.objectif import Objectif
from app.models.tache import Tache
from app.models.user import User


async def test_create_tache_with_objectif(client: AsyncClient, db, auth_headers: dict, user: User):
    objectif = Objectif(titre="Q1", owner_id=user.id)
    db.add(objectif)
    await db.commit()
    await db.refresh(objectif)

    response = await client.post(
        "/taches/",
        json={"titre": "Appeler le client", "objectif_id": objectif.id},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["objectif_id"] == objectif.id


async def test_tache_creation_without_links_is_optional(client: AsyncClient, auth_headers: dict):
    response = await client.post("/taches/", json={"titre": "Tâche libre"}, headers=auth_headers)
    assert response.status_code == 201
    assert response.json()["entreprise_id"] is None
    assert response.json()["objectif_id"] is None


async def test_other_user_cannot_access_tache(
    client: AsyncClient, db, other_headers: dict, user: User
):
    tache = Tache(titre="Privée", owner_id=user.id)
    db.add(tache)
    await db.commit()
    await db.refresh(tache)

    response = await client.get(f"/taches/{tache.id}", headers=other_headers)
    assert response.status_code == 403


async def test_list_taches_filters_by_statut(client: AsyncClient, auth_headers: dict):
    await client.post("/taches/", json={"titre": "T1", "statut": "termine"}, headers=auth_headers)
    await client.post("/taches/", json={"titre": "T2", "statut": "a_faire"}, headers=auth_headers)

    response = await client.get("/taches/?statut=termine", headers=auth_headers)
    body = response.json()["items"]
    assert len(body) == 1
    assert body[0]["titre"] == "T1"


async def test_list_taches_includes_entreprise_and_objectif_names(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    entreprise = Entreprise(nom="Acme", siren_siret="12345678901234", owner_id=user.id)
    objectif = Objectif(titre="Q1", owner_id=user.id)
    db.add_all([entreprise, objectif])
    await db.commit()
    await db.refresh(entreprise)
    await db.refresh(objectif)

    await client.post(
        "/taches/",
        json={"titre": "Rattachée", "entreprise_id": entreprise.id, "objectif_id": objectif.id},
        headers=auth_headers,
    )
    await client.post("/taches/", json={"titre": "Libre"}, headers=auth_headers)

    response = await client.get("/taches/", headers=auth_headers)
    body = {item["titre"]: item for item in response.json()["items"]}
    assert body["Rattachée"]["entreprise_nom"] == "Acme"
    assert body["Rattachée"]["objectif_titre"] == "Q1"
    assert body["Libre"]["entreprise_nom"] is None
    assert body["Libre"]["objectif_titre"] is None


async def test_list_taches_sorts_by_entreprise_nom(client: AsyncClient, db, auth_headers: dict, user: User):
    e_z = Entreprise(nom="Zeta", siren_siret="11111111111111", owner_id=user.id)
    e_a = Entreprise(nom="Alpha", siren_siret="22222222222222", owner_id=user.id)
    db.add_all([e_z, e_a])
    await db.commit()
    await db.refresh(e_z)
    await db.refresh(e_a)

    await client.post("/taches/", json={"titre": "T-Zeta", "entreprise_id": e_z.id}, headers=auth_headers)
    await client.post("/taches/", json={"titre": "T-Alpha", "entreprise_id": e_a.id}, headers=auth_headers)

    response = await client.get(
        "/taches/?sort_by=entreprise_nom&sort_order=asc", headers=auth_headers
    )
    titres = [item["titre"] for item in response.json()["items"]]
    assert titres.index("T-Alpha") < titres.index("T-Zeta")
