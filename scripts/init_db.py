#!/usr/bin/env python3
"""
Initialize MongoDB with required indexes and default admin user.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from app.database.connection import connect_to_mongodb, get_async_db
from app.repositories.user_repository import UserRepository
from app.models.documents import UserRole
from app.core.config import settings


async def main():
    print("Initializing MongoDB...")
    await connect_to_mongodb()
    db = get_async_db()
    user_repo = UserRepository(db)

    # Create admin user if it doesn't exist
    if not await user_repo.email_exists(settings.ADMIN_EMAIL):
        admin = await user_repo.create(
            name=settings.ADMIN_NAME,
            email=settings.ADMIN_EMAIL,
            password=settings.ADMIN_PASSWORD,
            role=UserRole.ADMIN,
        )
        print(f"✓ Admin user created: {settings.ADMIN_EMAIL}")
    else:
        print(f"✓ Admin user already exists: {settings.ADMIN_EMAIL}")

    print("✓ MongoDB initialized successfully")


if __name__ == "__main__":
    asyncio.run(main())
