"""Bootstrap : crée le premier compte Admin (FR-001 — aucune auto-inscription
possible, un Admin doit déjà exister pour en créer d'autres via l'application).

Usage :
    docker compose exec backend python -m app.cli --email admin@example.com --name Admin

Le mot de passe est saisi de façon interactive (jamais en argument de ligne de
commande, pour ne pas apparaître dans l'historique shell ni la liste des
processus) et haché avec la même fonction que le reste de l'application
(auth_service.hash_password) — pas de logique de hashing dupliquée.
"""

import argparse
import asyncio
import getpass

from sqlalchemy import select

from app.db import async_session_factory
from app.domain.enums.user_role import UserRole
from app.models.user import User
from app.services.auth_service import hash_password


async def _create_admin(email: str, name: str, password: str) -> None:
    async with async_session_factory() as db:
        existing = await db.scalar(select(User.id).where(User.email == email))
        if existing:
            print(f"Un compte existe déjà pour {email} (id={existing}) — rien à faire.")
            return
        user = User(
            email=email, name=name, password_hash=hash_password(password), role=UserRole.ADMIN
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        print(f"Compte Admin créé : {user.email} (id={user.id})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Crée le premier compte Admin (FR-001).")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()

    password = getpass.getpass("Mot de passe : ")
    if password != getpass.getpass("Confirmer le mot de passe : "):
        raise SystemExit("Les mots de passe ne correspondent pas.")
    if len(password) < 8:
        raise SystemExit("Le mot de passe doit contenir au moins 8 caractères.")

    asyncio.run(_create_admin(args.email, args.name, password))


if __name__ == "__main__":
    main()
