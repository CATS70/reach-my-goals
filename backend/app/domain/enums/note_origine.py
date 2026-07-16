from enum import StrEnum


class NoteOrigine(StrEnum):
    """Origine d'une note : saisie manuelle ou capture via l'extension Chrome (FR-054)."""

    MANUEL = "manuel"
    EXTENSION = "extension"
