# Uni Dashboard - Professional University Admission Agent

A RAG-powered dashboard for managing student records and providing university-specific advice.

## Features
- **Student CRUD**: Efficiently manage student profiles in MongoDB Atlas.
- **RAG Architecture**: Semantic search across university data using Hugging Face embeddings.
- **Real-time Scraper**: Automated data acquisition via Apify when records are missing.
- **FastAPI Backend**: High-performance asynchronous API.

## Setup
1. Clone the repository.
2. Install dependencies: `pip install -r requirements.txt`
3. Configure `.env` using `.env.example`.
4. Run the server: `uvicorn app.main:app --reload --port 8001`

## API Endpoints
- `POST /query`: Analyze user queries (Inquiry, CRUD, Comparison).
- `POST /students`: Add new student records.
- `GET /docs`: Interactive API documentation (Swagger).
