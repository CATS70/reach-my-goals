from enum import StrEnum


class TargetType(StrEnum):
    """Type de fiche cible pour les notes et la fiche active de l'extension Chrome.

    FR-012, FR-016.
    """

    ENTREPRISE = "entreprise"
    DIRIGEANT = "dirigeant"
