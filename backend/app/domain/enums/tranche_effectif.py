from enum import StrEnum


class TrancheEffectif(StrEnum):
    """Tranche d'effectif salarié d'une entreprise, liste fermée validée avec l'utilisateur."""

    ZERO = "0 salarié"
    UN_OU_DEUX = "1 ou 2 salariés"
    TROIS_A_CINQ = "3 à 5 salariés"
    SIX_A_NEUF = "6 à 9 salariés"
    DIX_A_DIX_NEUF = "10 à 19 salariés"
    VINGT_A_QUARANTE_NEUF = "20 à 49 salariés"
    CINQUANTE_A_QUATRE_VINGT_DIX_NEUF = "50 à 99 salariés"
    CENT_A_CENT_QUATRE_VINGT_DIX_NEUF = "100 à 199 salariés"
    DEUX_CENTS_A_DEUX_CENT_QUARANTE_NEUF = "200 à 249 salariés"
    DEUX_CENT_CINQUANTE_A_QUATRE_CENT_QUATRE_VINGT_DIX_NEUF = "250 à 499 salariés"
    CINQ_CENTS_A_NEUF_CENT_QUATRE_VINGT_DIX_NEUF = "500 à 999 salariés"
    MILLE_A_MILLE_NEUF_CENT_QUATRE_VINGT_DIX_NEUF = "1 000 à 1 999 salariés"
    DEUX_MILLE_A_QUATRE_MILLE_NEUF_CENT_QUATRE_VINGT_DIX_NEUF = "2 000 à 4 999 salariés"
