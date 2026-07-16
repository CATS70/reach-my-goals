from httpx import AsyncClient

from app.domain.enums.note_origine import NoteOrigine
from app.domain.enums.target_type import TargetType
from app.models.entreprise import Entreprise
from app.models.note import Note
from app.models.user import User


async def test_create_note_manually_on_entreprise(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # FR-056
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    response = await client.post(
        f"/entreprises/{entreprise.id}/notes",
        json={"contenu": "Premier contact"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["contenu"] == "Premier contact"
    assert body["origine"] == "manuel"


async def test_create_note_rejected_for_non_owner(
    client: AsyncClient, db, other_headers: dict, user: User
):
    # FR-003
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)

    response = await client.post(
        f"/entreprises/{entreprise.id}/notes", json={"contenu": "Intrusion"}, headers=other_headers
    )
    assert response.status_code == 403


async def test_author_can_update_own_note(client: AsyncClient, db, auth_headers: dict, user: User):
    # FR-057
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    note = Note(
        contenu="Brouillon",
        cible_type=TargetType.ENTREPRISE,
        cible_id=entreprise.id,
        created_by_id=user.id,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    response = await client.patch(
        f"/notes/{note.id}", json={"contenu": "Version corrigée"}, headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["contenu"] == "Version corrigée"


async def test_non_author_cannot_update_note(
    client: AsyncClient, db, other_headers: dict, user: User
):
    # EC-014
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    note = Note(
        contenu="Brouillon",
        cible_type=TargetType.ENTREPRISE,
        cible_id=entreprise.id,
        created_by_id=user.id,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    response = await client.patch(
        f"/notes/{note.id}", json={"contenu": "Modifié par un tiers"}, headers=other_headers
    )
    assert response.status_code == 403


async def test_admin_can_update_any_note(
    client: AsyncClient, db, admin_headers: dict, user: User
):
    # FR-004
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    note = Note(
        contenu="Brouillon",
        cible_type=TargetType.ENTREPRISE,
        cible_id=entreprise.id,
        created_by_id=user.id,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    response = await client.patch(
        f"/notes/{note.id}", json={"contenu": "Corrigé par un Admin"}, headers=admin_headers
    )
    assert response.status_code == 200


async def test_author_can_delete_own_note(client: AsyncClient, db, auth_headers: dict, user: User):
    # FR-058
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    note = Note(
        contenu="À supprimer",
        cible_type=TargetType.ENTREPRISE,
        cible_id=entreprise.id,
        created_by_id=user.id,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    response = await client.delete(f"/notes/{note.id}", headers=auth_headers)
    assert response.status_code == 204

    remaining = await client.get(f"/entreprises/{entreprise.id}/notes", headers=auth_headers)
    assert remaining.json() == []


async def test_non_author_cannot_delete_note(
    client: AsyncClient, db, other_headers: dict, user: User
):
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    note = Note(
        contenu="Protégée",
        cible_type=TargetType.ENTREPRISE,
        cible_id=entreprise.id,
        created_by_id=user.id,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    response = await client.delete(f"/notes/{note.id}", headers=other_headers)
    assert response.status_code == 403


async def test_extension_origin_note_is_also_editable_by_author(
    client: AsyncClient, db, auth_headers: dict, user: User
):
    # Choix produit : pas de distinction manuel/extension pour l'édition/suppression
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    note = Note(
        contenu="Capturé depuis le web",
        cible_type=TargetType.ENTREPRISE,
        cible_id=entreprise.id,
        created_by_id=user.id,
        origine=NoteOrigine.EXTENSION,
        url_source="https://example.com",
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    response = await client.patch(
        f"/notes/{note.id}", json={"contenu": "Correction manuelle"}, headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["contenu"] == "Correction manuelle"


async def test_update_note_not_found(client: AsyncClient, auth_headers: dict):
    response = await client.patch("/notes/999999", json={"contenu": "x"}, headers=auth_headers)
    assert response.status_code == 404


async def test_former_owner_cannot_modify_note_after_ownership_transfer(
    client: AsyncClient,
    db,
    auth_headers: dict,
    admin_headers: dict,
    user: User,
    other_user: User,
):
    # Sécurité : après transfert (FR-005), le créateur perd l'accès à la fiche et ne
    # doit plus pouvoir modifier/supprimer sa note, même s'il en reste l'auteur.
    entreprise = Entreprise(nom="Acme", siren_siret="123456789", owner_id=user.id)
    db.add(entreprise)
    await db.commit()
    await db.refresh(entreprise)
    note = Note(
        contenu="Avant transfert",
        cible_type=TargetType.ENTREPRISE,
        cible_id=entreprise.id,
        created_by_id=user.id,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)

    transfer = await client.post(
        f"/admin/users/{user.id}/transfer",
        json={"target_user_id": other_user.id, "entreprise_ids": [entreprise.id]},
        headers=admin_headers,
    )
    assert transfer.status_code == 204

    response = await client.patch(
        f"/notes/{note.id}", json={"contenu": "Tentative post-transfert"}, headers=auth_headers
    )
    assert response.status_code == 403

    # Un Admin garde la main malgré tout (FR-004)
    admin_response = await client.patch(
        f"/notes/{note.id}", json={"contenu": "Corrigé par un Admin"}, headers=admin_headers
    )
    assert admin_response.status_code == 200
