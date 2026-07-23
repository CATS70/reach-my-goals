import codecs
import csv
import io
import logging
from collections.abc import Iterator
from datetime import UTC, datetime

from fastapi import BackgroundTasks, UploadFile
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.settings import settings
from app.db import async_session_factory
from app.domain.enums.import_status import ImportStatus
from app.models.entreprise import Entreprise
from app.models.import_job import ImportJob
from app.models.import_row_error import ImportRowError
from app.models.modele_import import ModeleImport
from app.schemas.entreprise import EntrepriseCreate
from app.schemas.import_job import ModeleImportCreate

logger = logging.getLogger(__name__)

BATCH_SIZE = 500


def _detect_encoding(sample: bytes) -> str:
    """Détecte l'encodage du fichier CSV à partir de son BOM éventuel.

    Excel produit selon les cas de l'UTF-8 avec BOM, de l'UTF-16 avec BOM (export
    "CSV UTF-16"), ou de l'ANSI/Windows-1252 sans BOM (export "CSV" sur un poste
    français). cp1252 est utilisé en repli car il décode sans erreur n'importe quelle
    séquence d'octets (à la différence d'utf-8 strict), ce qui évite un crash sur un
    fichier non-UTF-8.
    """
    if sample.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    if sample.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16"
    try:
        sample.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1252"


def parse_csv_rows(file: UploadFile, delimiter: str) -> Iterator[dict[str, str]]:
    """Lit le CSV ligne par ligne, encodage détecté automatiquement (FR-027)."""
    raw = file.file.read()
    file.file.seek(0)
    encoding = _detect_encoding(raw)
    wrapper = io.TextIOWrapper(file.file, encoding=encoding)
    reader = csv.DictReader(wrapper, delimiter=delimiter)
    yield from reader


def apply_mapping(raw_row: dict[str, str], mapping: dict[str, str]) -> dict[str, str]:
    """Applique le mapping colonne → champ. Une cellule vide est omise (champ optionnel non
    fourni) plutôt que transmise comme chaîne vide, qui échouerait la validation des champs
    à choix contraint (tranche_effectif, code_naf)."""
    result: dict[str, str] = {}
    for source_column, target_field in mapping.items():
        value = (raw_row.get(source_column) or "").strip()
        if value:
            result[target_field] = value
    return result


async def list_modeles(db: AsyncSession) -> list[ModeleImport]:
    """Liste les modèles de mapping existants, partagés entre tous les utilisateurs (FR-028)."""
    result = await db.execute(select(ModeleImport).order_by(ModeleImport.nom))
    return list(result.scalars().all())


async def create_modele(
    db: AsyncSession, data: ModeleImportCreate, created_by_id: int
) -> ModeleImport:
    """Sauvegarde un mapping de colonnes comme modèle réutilisable (FR-030)."""
    modele = ModeleImport(
        nom=data.nom,
        mapping_colonnes=data.mapping_colonnes,
        delimiteur=data.delimiteur,
        created_by_id=created_by_id,
    )
    db.add(modele)
    await db.commit()
    await db.refresh(modele)
    return modele


async def get_import_job_or_404(db: AsyncSession, job_id: int) -> ImportJob:
    """Récupère un job d'import par id. Lève NotFoundError si absent."""
    job = await db.get(ImportJob, job_id)
    if not job:
        raise NotFoundError("ImportJob")
    return job


async def list_import_errors(db: AsyncSession, job_id: int) -> list[ImportRowError]:
    """Liste détaillée des lignes rejetées d'un import, ordonnées par numéro de ligne (FR-032)."""
    stmt = (
        select(ImportRowError)
        .where(ImportRowError.import_job_id == job_id)
        .order_by(ImportRowError.row_number)
    )
    return list((await db.execute(stmt)).scalars().all())


async def _record_error(
    db: AsyncSession, job_id: int, row_number: int, raw_data: dict, reason: str
) -> None:
    db.add(
        ImportRowError(
            import_job_id=job_id, row_number=row_number, raw_data=raw_data, reason=reason
        )
    )


async def _process_row(
    db: AsyncSession, job_id: int, row_number: int, mapped_row: dict[str, str], owner_id: int
) -> bool:
    """Retourne True si la ligne a été importée, False si rejetée (EC-004, FR-031, FR-033)."""
    try:
        validated = EntrepriseCreate.model_validate(mapped_row)
    except ValidationError as exc:
        await _record_error(
            db, job_id, row_number, mapped_row, reason=f"validation: {exc.errors()[0]['msg']}"
        )
        return False

    existing = await db.scalar(
        select(Entreprise.id).where(Entreprise.siren_siret == validated.siren_siret)
    )
    if existing:
        await _record_error(
            db, job_id, row_number, mapped_row, reason="doublon (SIREN/SIRET déjà existant)"
        )
        return False

    db.add(Entreprise(**validated.model_dump(), owner_id=owner_id))
    return True


async def _process_import(
    db: AsyncSession,
    job_id: int,
    file: UploadFile,
    mapping: dict[str, str],
    delimiter: str,
    owner_id: int,
) -> None:
    job = await db.get(ImportJob, job_id)
    job.status = ImportStatus.PROCESSING
    await db.commit()

    success = errors = row_number = 0
    for row_number, raw_row in enumerate(parse_csv_rows(file, delimiter), start=1):
        mapped = apply_mapping(raw_row, mapping)
        ok = await _process_row(db, job_id, row_number, mapped, owner_id)
        success += int(ok)
        errors += int(not ok)
        if row_number % BATCH_SIZE == 0:
            await db.commit()

    await db.commit()
    job = await db.get(ImportJob, job_id)
    job.status = ImportStatus.DONE
    job.total_rows = row_number
    job.success_count = success
    job.error_count = errors
    job.finished_at = datetime.now(UTC)
    await db.commit()


async def _process_import_in_background(
    job_id: int, file: UploadFile, mapping: dict[str, str], delimiter: str, owner_id: int
) -> None:
    """Ouvre sa propre session : la session de la requête est fermée quand ce code s'exécute.

    NFR-007 : une exception inattendue (ex. perte de connexion DB) ne doit jamais
    laisser le job bloqué en "processing" indéfiniment — statut neutre qui masquerait
    un échec total à l'utilisateur. Toute exception non gérée par `_process_import`
    fait donc passer le job en "failed" explicitement, dans une session dédiée
    (la session ayant servi au traitement a pu être invalidée par l'exception).
    """
    try:
        async with async_session_factory() as db:
            await _process_import(db, job_id, file, mapping, delimiter, owner_id)
    except Exception:
        logger.exception("Import CSV en tâche de fond échoué job_id=%s", job_id)
        async with async_session_factory() as db:
            job = await db.get(ImportJob, job_id)
            if job and job.status != ImportStatus.DONE:
                job.status = ImportStatus.FAILED
                job.finished_at = datetime.now(UTC)
                await db.commit()


async def start_import(
    db: AsyncSession,
    background_tasks: BackgroundTasks,
    file: UploadFile,
    mapping: dict[str, str],
    delimiter: str,
    user_id: int,
) -> ImportJob:
    """Démarre un import CSV d'entreprises (FR-027 à FR-033).

    Traite en synchrone si le fichier est sous le seuil `csv_async_threshold_rows`,
    sinon délègue à une tâche de fond (`_process_import_in_background`).
    """
    job = ImportJob(delimiter=delimiter, column_mapping=mapping, created_by_id=user_id)
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Comptage des lignes par lecture d'octets (seule exception au streaming, le temps du comptage)
    # pour décider du traitement sync/async — la donnée n'est jamais conservée ni parsée à ce stade.
    content = await file.read()
    row_count = content.count(b"\n")
    await file.seek(0)

    if row_count > settings.csv_async_threshold_rows:
        background_tasks.add_task(
            _process_import_in_background, job.id, file, mapping, delimiter, user_id
        )
    else:
        await _process_import(db, job.id, file, mapping, delimiter, user_id)
        await db.refresh(job)

    return job
