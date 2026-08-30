"""
User repository — all MongoDB operations for the users collection.
"""
from datetime import datetime, timezone
from typing import Optional, List
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.documents import UserRole, now_utc
from app.core.security import hash_password


class UserRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.users

    async def create(
        self,
        name: str,
        email: str,
        password: str,
        role: UserRole = UserRole.USER,
    ) -> dict:
        doc = {
            "name": name,
            "email": email,
            "passwordHash": hash_password(password),
            "role": role.value,
            "createdAt": now_utc(),
            "updatedAt": now_utc(),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def get_by_email(self, email: str) -> Optional[dict]:
        return await self.collection.find_one({"email": email})

    async def get_by_id(self, user_id: str) -> Optional[dict]:
        try:
            return await self.collection.find_one({"_id": ObjectId(user_id)})
        except Exception:
            return None

    async def get_all(self, skip: int = 0, limit: int = 50) -> List[dict]:
        cursor = self.collection.find({}).skip(skip).limit(limit).sort("createdAt", -1)
        return await cursor.to_list(length=limit)

    async def count(self) -> int:
        return await self.collection.count_documents({})

    async def email_exists(self, email: str) -> bool:
        doc = await self.collection.find_one({"email": email}, {"_id": 1})
        return doc is not None

    async def get_or_create_firebase_user(
        self,
        email: str,
        name: Optional[str] = None,
        role: UserRole = UserRole.USER,
        firebase_uid: Optional[str] = None,
    ) -> dict:
        user = await self.get_by_email(email)
        if user:
            updates = {}
            if name and (not user.get("name") or user.get("name") == email.split("@")[0]):
                updates["name"] = name
            if firebase_uid and not user.get("firebaseUid"):
                updates["firebaseUid"] = firebase_uid
            if updates:
                updates["updatedAt"] = now_utc()
                await self.collection.update_one({"_id": user["_id"]}, {"$set": updates})
                user.update(updates)
            return user

        display_name = name or email.split("@")[0].capitalize()
        role_val = role.value if hasattr(role, "value") else str(role)
        doc = {
            "name": display_name,
            "email": email,
            "passwordHash": "",
            "role": role_val,
            "firebaseUid": firebase_uid,
            "createdAt": now_utc(),
            "updatedAt": now_utc(),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc
