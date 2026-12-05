import argparse
import asyncio
import getpass

from sqlalchemy import func, select

from app.core.security import hash_password
from app.db.session import SessionFactory, engine
from app.models.accounts import Admin


async def create_owner(email: str, password: str) -> None:
    normalized_email = email.strip().casefold()
    if "@" not in normalized_email:
        raise ValueError("A valid owner email is required")
    if len(password) < 12:
        raise ValueError("Owner password must contain at least 12 characters")

    async with SessionFactory() as db, db.begin():
        owner_count = await db.scalar(select(func.count()).select_from(Admin))
        if owner_count:
            raise RuntimeError("An owner account already exists")
        db.add(
            Admin(
                email=email.strip(),
                normalized_email=normalized_email,
                password_hash=hash_password(password),
                is_active=True,
            )
        )


async def create_owner_and_close(email: str, password: str) -> None:
    try:
        await create_owner(email, password)
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the single private owner account")
    parser.add_argument("email")
    args = parser.parse_args()
    password = getpass.getpass("Owner password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match")
    asyncio.run(create_owner_and_close(args.email, password))
    print("Owner account created.")


if __name__ == "__main__":
    main()
