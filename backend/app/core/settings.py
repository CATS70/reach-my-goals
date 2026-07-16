from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    app_name: str = "Reach My Goals"
    app_version: str = "0.1.0"
    debug: bool = False

    # Base de données
    database_url: str
    db_pool_size: int = 5
    db_max_overflow: int = 10

    # Sécurité / JWT
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    jwt_refresh_days: int = 30

    # Cookies (refresh token httpOnly)
    cookie_secure: bool = False
    cookie_samesite: str = "lax"

    # CORS
    allowed_origins: list[str] = ["http://localhost:3000"]

    # API tierce d'enrichissement des dirigeants (NFR-003 : jamais en dur)
    # Fournisseur retenu : recherche-entreprises.api.gouv.fr — service public gratuit,
    # sans clé requise. enrichment_api_key reste optionnelle pour un futur fournisseur
    # qui en exigerait une (le fournisseur n'est pas figé, cf. spec-final.md).
    enrichment_api_url: str
    enrichment_api_key: str = ""
    enrichment_api_retry_attempts: int = 3
    enrichment_api_timeout_seconds: float = 10.0

    # Import CSV en masse
    csv_async_threshold_rows: int = 2000
    max_upload_size_bytes: int = 5_000_000

    # Enrichissement en masse des dirigeants (FR-044 à FR-046) — seuil bas car chaque
    # entreprise implique un appel réseau à l'API tierce (avec retries), contrairement
    # aux lignes CSV qui sont de simples insertions.
    dirigeant_enrichment_async_threshold: int = 20

    # JWT de contexte pour l'extension Chrome (FR-052, NFR-006) — privilège minimal :
    # n'autorise qu'une seule action (attacher du contenu à la fiche qu'il désigne).
    extension_context_token_expire_hours: int = 8

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


settings = Settings()
