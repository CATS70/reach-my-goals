import io

import pytest
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.domain.enums.target_type import TargetType
from app.models.entreprise import Entreprise
from app.models.user import User
from app.schemas.entreprise import EntrepriseCreate
from app.schemas.pagination import PaginationParams
from app.services import auth_service, csv_import_service, entreprise_service, extension_service
from app.services.authorization import check_owner_or_admin


def test_hash_password_round_trip():
    hashed = auth_service.hash_password("super-secret")
    assert hashed != "super-secret"
    assert auth_service.verify_password("super-secret", hashed)
    assert not auth_service.verify_password("wrong", hashed)


def test_decode_token_rejects_wrong_type():
    token = auth_service.create_refresh_token(1)
    with pytest.raises(UnauthorizedError):
        auth_service.decode_token(token, expected_type="access")


def test_check_owner_or_admin_allows_owner(admin_user: User):
    check_owner_or_admin(admin_user.id, admin_user)  # ne lève pas


async def test_check_owner_or_admin_rejects_non_owner(
    db: AsyncSession, user: User, other_user: User
):
    with pytest.raises(ForbiddenError):
        check_owner_or_admin(user.id, other_user)


async def test_list_entreprises_paginates_results(db: AsyncSession, user: User):
    for i in range(3):
        db.add(Entreprise(nom=f"E{i}", siren_siret=f"{i:09d}", owner_id=user.id))
    await db.commit()

    items, total = await entreprise_service.list_entreprises(
        db, user, PaginationParams(page=1, size=2)
    )
    assert total == 3
    assert len(items) == 2


def test_create_and_decode_context_token_round_trip(user: User):
    token = auth_service.create_context_token(user.id, TargetType.ENTREPRISE, 17, "Acme")
    claims = auth_service.decode_context_token(token)
    assert claims.user_id == user.id
    assert claims.target_type == TargetType.ENTREPRISE
    assert claims.target_id == 17
    assert claims.nom == "Acme"


def test_decode_context_token_rejects_regular_access_token(user: User):
    # Un JWT de session ne doit pas pouvoir servir de JWT de contexte (NFR-006)
    access_token = auth_service.create_access_token(user.id)
    with pytest.raises(UnauthorizedError):
        auth_service.decode_context_token(access_token)


async def test_receive_extension_content_rejects_deleted_target(
    db: AsyncSession, user: User
):
    # FR-055, EC-013 : la fiche a été supprimée entre la génération du JWT et l'envoi
    claims = auth_service.decode_context_token(
        auth_service.create_context_token(user.id, TargetType.ENTREPRISE, 999999, "Fantôme")
    )
    with pytest.raises(NotFoundError):
        await extension_service.receive_extension_content(
            db, claims, "contenu", "https://example.test"
        )


def test_apply_mapping_maps_source_columns_to_target_fields():
    raw_row = {"nom": "Acme", "siren": "123456789"}
    mapping = {"nom": "nom", "siren": "siren_siret"}
    result = csv_import_service.apply_mapping(raw_row, mapping)
    assert result == {"nom": "Acme", "siren_siret": "123456789"}


def test_parse_csv_rows_streams_rows_with_custom_delimiter():
    content = b"nom;siren\nAcme;123456789\n"
    file = UploadFile(filename="test.csv", file=io.BytesIO(content))
    rows = list(csv_import_service.parse_csv_rows(file, ";"))
    assert rows == [{"nom": "Acme", "siren": "123456789"}]


def test_entreprise_create_rejects_invalid_siren_length():
    with pytest.raises(ValueError):
        EntrepriseCreate(nom="Bad", siren_siret="12345")
