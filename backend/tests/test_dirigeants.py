from httpx import AsyncClient

from app.models.dirigeant import Dirigeant
from app.models.entreprise import Entreprise
from app.models.user import User


async def test_list_dirigeants_includes_entreprise_name(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-059
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    db.add(Dirigeant(nom="Jean Dupont", fonction="Gérant", entreprise_id=entreprise.id))
    await db.commit()

    response = await client.get("/dirigeants/", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["nom"] == "Jean Dupont"
    assert body["items"][0]["entreprise_nom"] == "Acme"


async def test_list_dirigeants_filters_by_nom(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-060
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    db.add_all(
        [
            Dirigeant(nom="Jean Dupont", entreprise_id=entreprise.id),
            Dirigeant(nom="Marie Martin", entreprise_id=entreprise.id),
        ]
    )
    await db.commit()

    response = await client.get("/dirigeants/?nom=dupont", headers=auth_headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["nom"] == "Jean Dupont"


async def test_list_dirigeants_filters_by_entreprise(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-060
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

    response = await client.get("/dirigeants/?entreprise=acme", headers=auth_headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["nom"] == "Jean Dupont"


async def test_list_dirigeants_sorts_by_column(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-060 (cohérent avec FR-036)
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    db.add_all(
        [
            Dirigeant(nom="Zoe", entreprise_id=entreprise.id),
            Dirigeant(nom="Alice", entreprise_id=entreprise.id),
        ]
    )
    await db.commit()

    response = await client.get(
        "/dirigeants/?sort_by=nom&sort_order=asc", headers=auth_headers
    )
    body = response.json()
    assert [d["nom"] for d in body["items"]] == ["Alice", "Zoe"]


async def test_list_dirigeants_only_includes_own_for_standard_user(
    client: AsyncClient, db, auth_headers: dict, admin_headers: dict, user: User, admin_user: User
):
    # FR-004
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

    response = await client.get("/dirigeants/", headers=auth_headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["nom"] == "Dirigeant User"

    admin_response = await client.get("/dirigeants/", headers=admin_headers)
    assert admin_response.json()["total"] == 2
