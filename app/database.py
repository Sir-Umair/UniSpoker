import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
from bson import ObjectId

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")
DB_NAME = os.getenv("DB_NAME", "uni_admission_db")

# True when MongoDB URI is missing or still has the Atlas placeholder
IS_MOCK_MODE = not MONGODB_URI or "<db_password>" in MONGODB_URI

if IS_MOCK_MODE:
    print("WARNING: MONGODB_URI not set or contains placeholder. Running in MOCK MODE.")
    client = None
    db = None
else:
    client = AsyncIOMotorClient(MONGODB_URI)
    db = client[DB_NAME]

students_collection     = db["students"]     if db is not None else None
universities_collection = db["universities"] if db is not None else None


# ── Helpers ──────────────────────────────────────────────────────────────────

def _to_query(student_id: str) -> dict:
    """Return a MongoDB filter dict for the given id (ObjectId or string)."""
    if ObjectId.is_valid(student_id):
        # Check both ObjectId and plain string to be safe (handles mixed data types)
        return {"_id": {"$in": [ObjectId(student_id), student_id]}}
    return {"_id": student_id}


def _serialize(doc: dict) -> dict:
    """Convert ObjectId → string so the doc is JSON-serialisable."""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc


import json
import uuid

LOCAL_STUDENTS_FILE = os.path.join(os.path.dirname(__file__), "local_students.json")

def _load_local_students():
    if not os.path.exists(LOCAL_STUDENTS_FILE):
        return []
    try:
        with open(LOCAL_STUDENTS_FILE, "r") as f:
            return json.load(f)
    except:
        return []

def _save_local_students(data):
    with open(LOCAL_STUDENTS_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ── Student CRUD ──────────────────────────────────────────────────────────────

async def get_all_students() -> list:
    try:
        if students_collection is not None:
            cursor = students_collection.find({}, {"vector": 0})
            return [_serialize(doc) async for doc in cursor]
    except Exception as e:
        print(f"WARNING: [DB] get_all_students failed ({e}). Using local store.")
    return _load_local_students()


async def get_student_by_id(student_id: str) -> dict | None:
    try:
        if students_collection is not None:
            doc = await students_collection.find_one(_to_query(student_id))
            if doc: 
                return _serialize(doc)
    except Exception as e:
        print(f"WARNING: [DB] get_student_by_id failed ({e}).")
    
    # Fallback to local store if not in DB or DB error
    local = _load_local_students()
    for s in local:
        if s.get("_id") == student_id or s.get("id") == student_id:
            return s
    return None


async def create_student(data: dict) -> str:
    """Insert a new student. Returns the new document's string id."""
    try:
        if students_collection is not None:
            result = await students_collection.insert_one(data.copy())
            return str(result.inserted_id)
    except Exception as e:
        print(f"WARNING: [DB] create_student failed ({e}). Using local store.")
        
    local = _load_local_students()
    new_id = str(uuid.uuid4())
    doc = data.copy()
    doc["_id"] = new_id
    local.append(doc)
    _save_local_students(local)
    return new_id


async def update_student(student_id: str, update_data: dict) -> bool:
    """Apply a partial update. Returns True if a document was modified."""
    try:
        if students_collection is not None:
            result = await students_collection.update_one(
                _to_query(student_id), {"$set": update_data}
            )
            if result.modified_count > 0:
                return True
    except Exception as e:
        print(f"WARNING: [DB] update_student failed ({e}).")
        
    local = _load_local_students()
    updated = False
    for s in local:
        if s.get("_id") == student_id or s.get("id") == student_id:
            s.update(update_data)
            updated = True
            break
    if updated:
        _save_local_students(local)
    return updated


async def delete_student(student_id: str) -> bool:
    """Delete a student. Returns True if a document was deleted."""
    try:
        if students_collection is not None:
            result = await students_collection.delete_one(_to_query(student_id))
            if result.deleted_count > 0:
                return True
    except Exception as e:
        print(f"WARNING: [DB] delete_student failed ({e}).")
        
    local = _load_local_students()
    new_local = [s for s in local if s.get("_id") != student_id and s.get("id") != student_id]
    if len(new_local) < len(local):
        _save_local_students(new_local)
        return True
    return False
