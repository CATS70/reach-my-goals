from httpx import AsyncClient

from app.models.dirigeant import Dirigeant
from app.models.entreprise import Entreprise
from app.models.objectif import Objectif
from app.models.user import User


async def _create_entreprise(
    db, user: User, nom: str = "Acme", siren: str = "12345678901234", activite: str | None = None
) -> Entreprise:
    entreprise = Entreprise(nom=nom, siren_siret=siren, owner_id=user.id, activite=activite)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    return entreprise


async def _create_dirigeant(db, entreprise: Entreprise, nom: str = "Jean Dupont") -> Dirigeant:
    dirigeant = Dirigeant(nom=nom, entreprise_id=entreprise.id)
    db.add(dirigeant)
    await db.commit()
    await db.refresh(dirigeant)
    return dirigeant


async def test_create_liste_with_objectif(client: AsyncClient, db, auth_headers: dict, user: User):
    objectif = Objectif(titre="Q1", owner_id=user.id)
    db.add(objectif)
    await db.commit()
    await db.refresh(objectif)

    response = await client.post(
        "/listes/", json={"nom": "Prospects Q1", "objectif_id": objectif.id}, headers=auth_headers
    )
    assert response.status_code == 201
    assert response.json()["objectif_id"] == objectif.id


async def test_create_liste_without_objectif_is_optional(client: AsyncClient, auth_headers: dict):
    response = await client.post("/listes/", json={"nom": "Libre"}, headers=auth_headers)
    assert response.status_code == 201
    assert response.json()["objectif_id"] is None


async def test_add_entreprise_and_dirigeant_to_liste(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    entreprise = await _create_entreprise(db, user, activite="Conseil en systèmes informatiques")
    dirigeant = await _create_dirigeant(db, entreprise)
    liste = (await client.post("/listes/", json={"nom": "L1"}, headers=auth_headers)).json()

    r1 = await client.post(
        f"/listes/{liste['id']}/items",
        json={"cible_type": "entreprise", "cible_id": entreprise.id},
        headers=auth_headers,
    )
    r2 = await client.post(
        f"/listes/{liste['id']}/items",
        json={"cible_type": "dirigeant", "cible_id": dirigeant.id},
        headers=auth_headers,
    )
    assert r1.status_code == 201
    assert r1.json()["cible_nom"] == "Acme"
    assert r1.json()["activite"] == "Conseil en systèmes informatiques"
    assert r2.status_code == 201
    assert r2.json()["cible_nom"] == "Jean Dupont"
    # L'activité affichée pour un dirigeant est celle de son unique entreprise (FK
    # obligatoire, un dirigeant ne peut pas être rattaché à plusieurs entreprises).
    assert r2.json()["activite"] == "Conseil en systèmes informatiques"

    items = (await client.get(f"/listes/{liste['id']}/items", headers=auth_headers)).json()
    assert {i["cible_nom"] for i in items} == {"Acme", "Jean Dupont"}
    assert all(i["activite"] == "Conseil en systèmes informatiques" for i in items)


async def test_liste_item_activite_is_null_when_not_set(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    entreprise = await _create_entreprise(db, user)
    liste = (await client.post("/listes/", json={"nom": "L1"}, headers=auth_headers)).json()

    response = await client.post(
        f"/listes/{liste['id']}/items",
        json={"cible_type": "entreprise", "cible_id": entreprise.id},
        headers=auth_headers,
    )
    assert response.json()["activite"] is None


async def test_add_duplicate_item_returns_explicit_conflict(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    entreprise = await _create_entreprise(db, user)
    liste = (await client.post("/listes/", json={"nom": "L1"}, headers=auth_headers)).json()

    body = {"cible_type": "entreprise", "cible_id": entreprise.id}
    first = await client.post(f"/listes/{liste['id']}/items", json=body, headers=auth_headers)
    second = await client.post(f"/listes/{liste['id']}/items", json=body, headers=auth_headers)

    assert first.status_code == 201
    assert second.status_code == 409
    assert "déjà" in second.json()["detail"]

    items = (await client.get(f"/listes/{liste['id']}/items", headers=auth_headers)).json()
    assert len(items) == 1


async def test_cannot_add_entreprise_not_owned(
    client: AsyncClient, db, auth_headers: dict, other_headers: dict, other_user: User
):
    entreprise = await _create_entreprise(db, other_user)
    liste = (await client.post("/listes/", json={"nom": "L1"}, headers=auth_headers)).json()

    response = await client.post(
        f"/listes/{liste['id']}/items",
        json={"cible_type": "entreprise", "cible_id": entreprise.id},
        headers=auth_headers,
    )
    assert response.status_code == 403


async def test_remove_item_from_liste(client: AsyncClient, db, auth_headers: dict, user: User):
    entreprise = await _create_entreprise(db, user)
    liste = (await client.post("/listes/", json={"nom": "L1"}, headers=auth_headers)).json()
    item = (
        await client.post(
            f"/listes/{liste['id']}/items",
            json={"cible_type": "entreprise", "cible_id": entreprise.id},
            headers=auth_headers,
        )
    ).json()

    response = await client.delete(f"/listes/{liste['id']}/items/{item['id']}", headers=auth_headers)
    assert response.status_code == 204

    items = (await client.get(f"/listes/{liste['id']}/items", headers=auth_headers)).json()
    assert items == []


async def test_duplicate_liste_to_another_objectif(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    entreprise = await _create_entreprise(db, user)
    objectif_a = Objectif(titre="A", owner_id=user.id)
    objectif_b = Objectif(titre="B", owner_id=user.id)
    db.add_all([objectif_a, objectif_b])
    await db.commit()
    await db.refresh(objectif_a)
    await db.refresh(objectif_b)

    liste = (
        await client.post(
            "/listes/", json={"nom": "Source", "objectif_id": objectif_a.id}, headers=auth_headers
        )
    ).json()
    await client.post(
        f"/listes/{liste['id']}/items",
        json={"cible_type": "entreprise", "cible_id": entreprise.id},
        headers=auth_headers,
    )

    response = await client.post(
        f"/listes/{liste['id']}/duplicate", json={"objectif_id": objectif_b.id}, headers=auth_headers
    )
    assert response.status_code == 201
    copie = response.json()
    assert copie["id"] != liste["id"]
    assert copie["objectif_id"] == objectif_b.id
    assert copie["nom"] == "Copie de Source"

    copie_items = (await client.get(f"/listes/{copie['id']}/items", headers=auth_headers)).json()
    assert len(copie_items) == 1
    assert copie_items[0]["cible_nom"] == "Acme"

    source_items = (await client.get(f"/listes/{liste['id']}/items", headers=auth_headers)).json()
    assert len(source_items) == 1


async def test_other_user_cannot_access_liste(
    client: AsyncClient, db, auth_headers: dict, other_headers: dict
):
    liste = (await client.post("/listes/", json={"nom": "Privée"}, headers=auth_headers)).json()
    response = await client.get(f"/listes/{liste['id']}", headers=other_headers)
    assert response.status_code == 403


async def test_delete_entreprise_removes_liste_items(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    entreprise = await _create_entreprise(db, user)
    liste = (await client.post("/listes/", json={"nom": "L1"}, headers=auth_headers)).json()
    await client.post(
        f"/listes/{liste['id']}/items",
        json={"cible_type": "entreprise", "cible_id": entreprise.id},
        headers=auth_headers,
    )

    delete_response = await client.delete(f"/entreprises/{entreprise.id}", headers=auth_headers)
    assert delete_response.status_code == 204

    items = (await client.get(f"/listes/{liste['id']}/items", headers=auth_headers)).json()
    assert items == []


async def test_delete_objectif_detaches_liste_without_deleting_it(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    objectif = Objectif(titre="Q1", owner_id=user.id)
    db.add(objectif)
    await db.commit()
    await db.refresh(objectif)

    liste = (
        await client.post(
            "/listes/", json={"nom": "L1", "objectif_id": objectif.id}, headers=auth_headers
        )
    ).json()

    await client.delete(f"/objectifs/{objectif.id}", headers=auth_headers)

    response = await client.get(f"/listes/{liste['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["objectif_id"] is None


async def test_update_liste_renames_and_changes_objectif(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    objectif = Objectif(titre="Q1", owner_id=user.id)
    db.add(objectif)
    await db.commit()
    await db.refresh(objectif)

    liste = (await client.post("/listes/", json={"nom": "Ancien nom"}, headers=auth_headers)).json()
    response = await client.patch(
        f"/listes/{liste['id']}",
        json={"nom": "Nouveau nom", "objectif_id": objectif.id},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["nom"] == "Nouveau nom"
    assert response.json()["objectif_id"] == objectif.id


async def test_delete_liste(client: AsyncClient, auth_headers: dict):
    liste = (await client.post("/listes/", json={"nom": "À supprimer"}, headers=auth_headers)).json()
    response = await client.delete(f"/listes/{liste['id']}", headers=auth_headers)
    assert response.status_code == 204

    get_response = await client.get(f"/listes/{liste['id']}", headers=auth_headers)
    assert get_response.status_code == 404


async def test_list_listes_filters_by_q(client: AsyncClient, auth_headers: dict):
    await client.post("/listes/", json={"nom": "Prospects chauds"}, headers=auth_headers)
    await client.post("/listes/", json={"nom": "Clients existants"}, headers=auth_headers)

    response = await client.get("/listes/?q=prospects", headers=auth_headers)
    body = response.json()["items"]
    assert len(body) == 1
    assert body[0]["nom"] == "Prospects chauds"
