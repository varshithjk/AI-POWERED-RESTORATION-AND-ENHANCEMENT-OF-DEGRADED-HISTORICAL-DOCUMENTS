"""
Document repository — MongoDB operations for the documents collection.
"""
from typing import Optional, List
from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from app.models.documents import DocumentStatus, now_utc


class DocumentRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.documents

    async def create(
        self,
        user_id: str,
        filename: str,
        original_path: str,
        mime_type: str,
        file_size: int,
        width: Optional[int] = None,
        height: Optional[int] = None,
        channels: Optional[int] = None,
    ) -> dict:
        doc = {
            "userId": user_id,
            "filename": filename,
            "originalPath": original_path,
            "mimeType": mime_type,
            "fileSize": file_size,
            "width": width,
            "height": height,
            "channels": channels,
            "status": DocumentStatus.UPLOADED.value,
            "createdAt": now_utc(),
            "updatedAt": now_utc(),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def get_by_id(self, doc_id: str, user_id: Optional[str] = None) -> Optional[dict]:
        try:
            query = {"_id": ObjectId(doc_id)}
            if user_id:
                query["userId"] = user_id
            return await self.collection.find_one(query)
        except Exception:
            return None

    async def get_by_user(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
    ) -> List[dict]:
        query = {"userId": user_id}
        if status:
            query["status"] = status
        cursor = (
            self.collection.find(query)
            .sort("createdAt", -1)
            .skip(skip)
            .limit(limit)
        )
        return await cursor.to_list(length=limit)

    async def count_by_user(self, user_id: str) -> int:
        return await self.collection.count_documents({"userId": user_id})

    async def get_all(self, skip: int = 0, limit: int = 50) -> List[dict]:
        cursor = self.collection.find({}).sort("createdAt", -1).skip(skip).limit(limit)
        return await cursor.to_list(length=limit)

    async def count(self) -> int:
        return await self.collection.count_documents({})

    async def update_status(
        self,
        doc_id: str,
        status: DocumentStatus,
        dimensions: Optional[dict] = None,
    ) -> bool:
        update = {"$set": {"status": status.value, "updatedAt": now_utc()}}
        if dimensions:
            update["$set"].update(dimensions)
        result = await self.collection.update_one(
            {"_id": ObjectId(doc_id)}, update
        )
        return result.modified_count > 0

    async def delete(self, doc_id: str, user_id: str) -> bool:
        result = await self.collection.delete_one(
            {"_id": ObjectId(doc_id), "userId": user_id}
        )
        return result.deleted_count > 0
