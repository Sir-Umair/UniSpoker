"""
FastAPI — University Admission Agent & Data Manager
====================================================

University RAG endpoints:
  POST   /query              — Smart RAG query (auto-scrapes on miss)
  POST   /scrape             — Manually seed a university into the RAG

Student CRUD endpoints:
  GET    /students           — List all students
  POST   /students           — Create student
  GET    /students/{id}      — Get student by ID
  PUT    /students/{id}      — Update student (partial)
  DELETE /students/{id}      — Delete student
"""

import re
import os
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

from .models import StudentProfile, StudentUpdate, UserQuery, ScrapeRequest
from .database import (
    IS_MOCK_MODE,
    students_collection,
    universities_collection,
    get_all_students,
    get_student_by_id,
    create_student,
    update_student,
    delete_student,
)
from .rag import vector_search
from .scraper import scrape_and_store

app = FastAPI(
    title="University Admission Agent & Data Manager",
    description=(
        "RAG-powered agent: scrapes real university data via Apify, "
        "stores HuggingFace embeddings in MongoDB Atlas, and answers "
        "admission queries instantly. Full student CRUD included."
    ),
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_DB_UNAVAILABLE = HTTPException(
    status_code=503,
    detail="MongoDB not connected. Add your Atlas password to .env and restart.",
)

# ─────────────────────────────────────────────────────────────────────────────
# University RAG
# ─────────────────────────────────────────────────────────────────────────────

@app.post("/query", summary="Query the RAG for university admission info")
async def process_query(user_query: UserQuery, background_tasks: BackgroundTasks):
    """
    Pipeline:
    1. Detect CRUD intent  →  redirect to REST student endpoints
    2. Optionally load student profile for personalised context
    3. MongoDB Atlas Vector Search  (falls back to mock keyword search in dev mode)
    4. Filter by target_university if specified
    5. Cache miss  →  trigger Apify background scrape, return retry hint
    6. Cache hit   →  return university data immediately
    """
    query_text  = user_query.query.lower()
    student_id  = user_query.student_id.strip() if user_query.student_id else None
    target_uni  = user_query.target_university.strip() if user_query.target_university else None

    # ── 1. CRUD intent guard (whole-word only, avoids "admissions" → "add") ──
    crud_keywords = {"add", "update", "delete", "create", "remove"}
    query_words   = set(re.findall(r"\b[a-z]+\b", query_text))
    matched       = query_words & crud_keywords
    if matched:
        return {
            "STATUS":     "Use REST Endpoints",
            "AGENT_NOTE": (
                f"CRUD intent detected ('{', '.join(matched)}'). "
                "Use the /students REST endpoints for student data operations."
            ),
            "ENDPOINTS": {
                "create": "POST /students",
                "list":   "GET  /students",
                "get":    "GET  /students/{id}",
                "update": "PUT  /students/{id}",
                "delete": "DELETE /students/{id}",
            },
        }

    # ── 2. Load student profile (personalised context) ───────────────────────
    student_data = None
    if student_id:
        student_data = await get_student_by_id(student_id)
        if not student_data:
            return {
                "STATUS": "Error",
                "AGENT_NOTE": f"Student ID '{student_id}' not found. Please check the ID in the Student Directory.",
                "CONTEXT": []
            }

    # ── 3. RAG vector search ─────────────────────────────────────────────────
    rag_context, data_source = await vector_search(user_query.query, universities_collection)

    # ── Deduplicate results by name (robust check) ───────────────────────────
    seen_names = set()
    unique_rag = []
    for u in rag_context:
        name = u.get("name", "").strip()
        if not name: continue
        
        # Normalize name for comparison: lower case, remove "University of", "University", punctuation
        norm_name = name.lower()
        norm_name = re.sub(r"\b(university|of|college|institute|tech|technology)\b", "", norm_name)
        norm_name = re.sub(r"[^\w\s]", "", norm_name).strip()
        
        if not norm_name: continue
        
        is_duplicate = False
        for seen in seen_names:
            # If normalized names are very similar (one is a subset of another or vice-versa)
            if norm_name in seen or seen in norm_name:
                is_duplicate = True
                break
        
        if not is_duplicate:
            seen_names.add(norm_name)
            unique_rag.append(u)
            
    rag_context = unique_rag

    # ── 4. Filter by target university ───────────────────────────────────────
    filtered = rag_context
    if target_uni and rag_context:
        filtered = [
            u for u in rag_context
            if target_uni.lower() in u.get("name", "").lower()
        ]

    # ── 5. Auto-Scrape Trigger ───────────────────────────────────────────────
    if not filtered and target_uni:
        from .scraper import scrape_and_store
        background_tasks.add_task(scrape_and_store, target_uni, universities_collection)
        return {
            "STATUS": "Scraping Started",
            "AGENT_NOTE": f"I couldn't find data for '{target_uni}' in my database. I've started an automatic background scrape. Please wait ~60s.",
            "CONTEXT": [],
            "DATA_SOURCE": "Auto-Scraper Triggered"
        }

    rag_context = filtered
    if not rag_context:
        data_source = "Agent Knowledge (No specific DB context found)"
    # ── 6. Generate final answer with LLM ─────────────────────────────────────
    # Build a fast, smooth dictionary-style fallback in case the LLM is slow/fails
    fallback_parts = []
    for u in rag_context:
        req = u.get("admission_requirements", {})
        fallback_parts.append(
            f"📌 **{u.get('name')}**\n"
            f"• GPA: {req.get('gpa', 'N/A')}\n"
            f"• SAT: {req.get('sat', 'N/A')}\n"
            f"• Fees: {u.get('fees', 'N/A')}\n"
            f"• Notes: {req.get('notes', '')[:200]}..."
        )
    
    note = "Here is the extracted data:\n\n" + "\n\n".join(fallback_parts) if fallback_parts else "No specific university data found."
    
    if student_data:
        note += f"\n\n*Agent Note: Evaluated for {student_data.get('name')} (GPA: {student_data.get('gpa')})*"
        
    try:
        from .embeddings import HF_TOKEN
        import httpx
        import json
        if HF_TOKEN:
            # We skip the external LLM call if it's too slow, keeping the agent fast
            # We keep the LLM code here but with a very short timeout, failing gracefully
            # to our clean dictionary fallback.
            context_data = [{"name": u.get("name"), "details": u.get("raw_text", "")[:800]} for u in rag_context]
            context_str = json.dumps(context_data)
            student_str = f"Student {student_data.get('name')} with GPA {student_data.get('gpa')}" if student_data else "No student context"
            
            prompt = (
                f"You are an admission agent. Answer concisely using ONLY the provided context.\n\n"
                f"Context: {context_str}\n"
                f"Student: {student_str}\n"
                f"Question: {user_query.query}\n"
            )
            
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.post(
                    "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.2",
                    headers={"Authorization": f"Bearer {HF_TOKEN}"},
                    json={"inputs": f"<s>[INST] {prompt} [/INST]", "parameters": {"max_new_tokens": 150, "temperature": 0.3}}
                )
                if res.status_code == 200:
                    text = res.json()[0].get("generated_text", "")
                    if "[/INST]" in text:
                        note = text.split("[/INST]")[-1].strip()
    except Exception as e:
        print(f"INFO: Fast fallback engaged. LLM Generation skipped: {e}")

    return {
        "STATUS":      "Success",
        "AGENT_NOTE":  note,
        "DATA_SOURCE": data_source,
        "CONTEXT":     rag_context,
    }


# ==============================================================================
# UNIVERSITY ADMIN ENDPOINTS
# ==============================================================================

@app.get("/universities")
async def list_universities():
    """List all scraped universities in the database."""
    if universities_collection is None:
        from .rag import _local_search
        return {"status": "success", "data": _local_search("", limit=100)}
    
    cursor = universities_collection.find({})
    results = []
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])
        if "vector" in doc:
            del doc["vector"]
        results.append(doc)
    return {"status": "success", "data": results}

@app.put("/universities/{uni_id}")
async def edit_university(uni_id: str, payload: dict):
    """Admin endpoint to manually edit university data."""
    if universities_collection is None:
        import os, json
        store_path = os.path.join(os.path.dirname(__file__), "local_rag_store.json")
        if os.path.exists(store_path):
            with open(store_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for i, u in enumerate(data):
                if u.get("name") == uni_id:
                    data[i].update(payload)
                    with open(store_path, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2)
                    return {"status": "success", "message": "Updated locally"}
        return {"status": "error", "message": "Mock DB unsupported for edits by ID"}
        
    from bson import ObjectId
    try:
        await universities_collection.update_one({"_id": ObjectId(uni_id)}, {"$set": payload})
        return {"status": "success", "message": "University updated successfully"}
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/universities/{uni_id}")
async def delete_university(uni_id: str):
    if universities_collection is None:
        import os, json
        store_path = os.path.join(os.path.dirname(__file__), "local_rag_store.json")
        if os.path.exists(store_path):
            with open(store_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            data = [u for u in data if u.get("name") != uni_id]
            with open(store_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            return {"status": "success"}
        return {"status": "error", "message": "Mock DB unsupported"}
        
    from bson import ObjectId
    try:
        await universities_collection.delete_one({"_id": ObjectId(uni_id)})
        return {"status": "success", "message": "University deleted successfully"}
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(e))



@app.post("/scrape", summary="Scrape a university and store it in the RAG")
async def scrape_university(request: ScrapeRequest, background_tasks: BackgroundTasks):
    """
    Triggers: Apify Google-Search scrape → HuggingFace embedding → MongoDB upsert.
    Runs in background. Use POST /query after ~60 s for instant results.
    """
    background_tasks.add_task(
        scrape_and_store, request.university_name, universities_collection
    )
    return {
        "STATUS":              "Scraping Started",
        "AGENT_NOTE":         (
            f"Real-world data for '{request.university_name}' is being scraped, "
            "embedded, and stored in the RAG. Query again in ~60 seconds."
        ),
        "university":          request.university_name,
        "retry_after_seconds": 60,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Student CRUD
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/students", summary="List all students")
async def list_students():
    students = await get_all_students()
    return {"STATUS": "Success", "count": len(students), "students": students}


@app.post("/students", summary="Create a new student profile", status_code=201)
async def create_student_endpoint(student: StudentProfile):
    data = student.model_dump(by_alias=True)
    data.pop("_id", None)           # let MongoDB generate the _id

    new_id = await create_student(data)
    return {"STATUS": "Created", "id": new_id}


@app.get("/students/{student_id}", summary="Get a student by ID")
async def get_student_endpoint(student_id: str):
    doc = await get_student_by_id(student_id)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Student '{student_id}' not found.")
    return {"STATUS": "Success", "student": doc}


@app.put("/students/{student_id}", summary="Update a student (partial update)")
async def update_student_endpoint(student_id: str, payload: StudentUpdate):
    # Only send fields the caller actually provided
    update_data = {k: v for k, v in payload.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields provided to update.")

    modified = await update_student(student_id, update_data)
    if not modified:
        raise HTTPException(status_code=404, detail=f"Student '{student_id}' not found.")
    return {"STATUS": "Updated", "id": student_id, "updated_fields": list(update_data.keys())}


@app.delete("/students/{student_id}", summary="Delete a student")
async def delete_student_endpoint(student_id: str):
    deleted = await delete_student(student_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Student '{student_id}' not found.")
    return {"STATUS": "Deleted", "id": student_id}


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)
