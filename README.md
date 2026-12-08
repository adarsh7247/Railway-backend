# RailVision AI — Backend

![Python](https://img.shields.io/badge/Python-3.14-blue) ![Django](https://img.shields.io/badge/Django-5.2-darkgreen) ![DRF](https://img.shields.io/badge/Django_REST_Framework-API-red) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-blue) ![LangChain](https://img.shields.io/badge/LangChain-RAG-blueviolet) ![Gemini](https://img.shields.io/badge/Google_Gemini-3_Flash-orange) ![Chroma](https://img.shields.io/badge/Chroma-Cloud-yellow)

Django REST API + multi-agent RAG backend for **RailVision AI** — an assistant that answers Indian Railways passenger queries from official railway documents, with sources cited.

Frontend: [adarsh7247/railvision-ai-frontend](https://github.com/adarsh7247/railvision-ai-frontend)

## Table of Contents

- [Demo](#demo)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Environment Variables](#environment-variables)
- [Database](#database)
- [API Reference](#api-reference)
- [Example Request](#example-request)
- [Knowledge Base](#knowledge-base)
- [Notes & Limitations](#notes--limitations)

## Demo

Working demo of the full app (frontend + this backend): [watch the demo video](https://github.com/user-attachments/assets/b072e79b-45c6-4f5a-ab47-21365aa7fc88)

## Features

- **Grounded RAG answers** — retrieves relevant rules from railway documents with MMR search over a Chroma vector store and answers with Google Gemini via LangChain, with sources cited.
- **Admin document management** — admins upload rule documents (PDF/TXT, up to 10 MB). Uploads stay **Pending** until approved. Approving indexes the document into Chroma **in the background**, so a large PDF never times out the request. Rejecting an approved document removes its indexed chunks, so it stops being answerable. Deleting removes the database record, the uploaded file, and its Chroma vectors.
- **Admin OTP login** — a 6-digit code is emailed to the admin (5-minute expiry, max 5 attempts); verifying it returns JWT tokens.
- **Ticket scanner** — extracts details from selectable PDF tickets (up to 10 MB, 50 pages). Image OCR is not configured (JPG/PNG return 501). The PNR endpoint only validates the 10-digit format — it does not fetch live PNR status.
- **Station & facility data** — station, platform, and facility CRUD with activity logs, plus admin dashboard stats and user management.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.14 |
| Framework | Django 5.2, Django REST Framework, SimpleJWT |
| Database | PostgreSQL |
| AI / RAG | LangChain, Google Gemini (`gemini-3-flash-preview`), Chroma Cloud |
| Other | PyPDF2 |

## Architecture

### Asking a question (RAG flow)

```mermaid
flowchart LR
    U[User] --> F[Next.js frontend]
    F -->|POST /api/rag/query/ {"question": "..."}| R[rag_query]
    R -->|MMR search fetch_k=20| C[(Chroma Cloud\nRailway_Rules_Knowledge)]
    C -->|retrieved chunks| R
    R -->|grounded prompt| G[Google Gemini]
    G -->|answer + sources| U
```

### Admin document lifecycle

```mermaid
flowchart LR
    A[Upload PDF/TXT] --> P[Pending]
    P -->|Approve| B[Background indexing]
    B --> I[Completed / Indexed]
    I -->|RAG answers from it| Q[Assistant]
    P -->|Reject| X[Chunks removed]
    I -->|Reject| X
    I -->|Delete| D[Record + file + vectors removed]
```

### How indexing works

1. Documents are split into 800-character chunks (100-character overlap).
2. Chunks are embedded and upserted into the Chroma Cloud collection `Railway_Rules_Knowledge`, with stable chunk IDs and metadata (`django_document_id`, category, source file).
3. A query retrieves with MMR search (`fetch_k=20`, `lambda_mult=0.7`) and Gemini generates a grounded answer from the retrieved chunks only.

## Project Structure

```
Railway-backend/
├── manage.py
├── requirements.txt
├── config/                 # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── api/                    # REST API app
│   ├── views.py            # Auth, admin, documents, ticket, RAG endpoints
│   ├── models.py           # RailwayDocument, Station, Platform, Facility
│   ├── serializers.py
│   └── urls.py             # All /api/ routes
├── rag/                    # RAG pipeline
│   ├── chain.py            # ask_rag: retrieve + generate
│   ├── ingest.py           # Index / delete document vectors
│   ├── retriever.py        # MMR retriever over Chroma
│   ├── llm.py              # Gemini client
│   ├── prompt.py           # Grounded answer prompt
│   └── config.py           # Collection, chunking, model settings
├── railway_documents/      # Base knowledge-base files (PDF/HTML)
├── documents/              # Station info files
├── .postman/               # Postman collection for the API
└── test_chroma.py          # Chroma connectivity check
```

## Installation

```bash
# 1. Clone the repo
git clone https://github.com/adarsh7247/Railway-backend.git
cd Railway-backend

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add a .env file (see Environment Variables)

# 5. Run migrations and start the server
python manage.py migrate
python manage.py runserver
```

The API runs at `http://127.0.0.1:8000/api/`. The frontend (Next.js) runs separately on `http://localhost:3000` and calls this API.

## Environment Variables

Create a `.env` file in the project root:

| Variable | Description |
| --- | --- |
| `SECRET_KEY` | Django secret key (generate one, never commit it) |
| `GOOGLE_API_KEY` | Google AI Studio API key |
| `GEMINI_MODEL` | Gemini model, e.g. `gemini-3-flash-preview` |
| `CHROMA_API_KEY` | Chroma Cloud API key |
| `CHROMA_TENANT` | Chroma Cloud tenant |
| `CHROMA_DATABASE` | Chroma Cloud database |
| `EMAIL_HOST_USER` | Gmail address for admin OTP emails |
| `EMAIL_HOST_PASSWORD` | Gmail App Password (16 characters, no spaces) |
| `POSTGRES_DB` | PostgreSQL database name |
| `POSTGRES_USER` | PostgreSQL username |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_HOST` | PostgreSQL host |
| `POSTGRES_PORT` | PostgreSQL port |

Never commit `.env` — it is gitignored.

## Database

PostgreSQL. Create the database, set the `POSTGRES_*` variables in `.env`, then apply migrations:

```bash
python manage.py migrate
```

## API Reference

Base URL: `/api/`

### Auth

| Endpoint | Description |
| --- | --- |
| `POST /api/auth/admin/send-otp/` | Email a 6-digit OTP to an admin |
| `POST /api/auth/admin/verify-otp/` | Verify OTP, returns JWT tokens |
| `POST /api/auth/register/` | User registration |
| `POST /api/auth/token/` | JWT login (email + password) |
| `POST /api/auth/token/refresh/` | Refresh JWT token |

### Admin documents

| Endpoint | Description |
| --- | --- |
| `GET /api/admin/documents/` | List documents (admin) |
| `POST /api/admin/documents/` | Upload a document (PDF/TXT, up to 10 MB) |
| `POST /api/admin/documents/<id>/verify/` | Approve / reject a document |
| `DELETE /api/admin/documents/<id>/` | Delete document, file, and its RAG chunks |
| `GET /api/admin/dashboard/` | Admin dashboard stats |
| `GET /api/admin/activities/` | Recent admin activity log |

### RAG & public data

| Endpoint | Description |
| --- | --- |
| `POST /api/rag/query/` | Ask the RAG assistant |
| `GET /api/documents/` | Public document list |
| `GET /api/stations/` | List stations |
| `GET /api/stations/<id>/` | Station detail |
| `GET /api/facilities/` | Facility finder |

### Ticket scanner

| Endpoint | Description |
| --- | --- |
| `GET /api/ticket/health/` | Ticket scanner health check |
| `POST /api/ticket/extract/` | Extract details from a PDF ticket |
| `POST /api/ticket/pnr/` | Validate a 10-digit PNR (format only) |

## Example Request

Ask the assistant a question:

```bash
curl -X POST http://127.0.0.1:8000/api/rag/query/ \
  -H "Content-Type: application/json" \
  -d '{"question": "AC First Class me free luggage kitna hai?"}'
```

Response:

```json
{
  "success": true,
  "question": "AC First Class me free luggage kitna hai?",
  "answer": "...",
  "sources": [...]
}
```

## Knowledge Base

Files in `railway_documents/` (plus `documents/`):

- `irctc_refund_rules.pdf` — IRCTC refund rules
- `irctc_terms_conditions.pdf` — IRCTC terms & conditions
- `railway_board_circular.pdf` — Railway Board circular
- `Rules & Regulations for the Agents.pdf` — agent rules
- `railway_luggage_rules.html` — luggage rules
- `railway_refund_rules.html` — refund rules

Categories covered: Refund & Cancellation, Luggage Policy, General Rules, Railway Board Circular, Station Facilities.

## Notes & Limitations

- The RAG pipeline needs Gemini + Chroma credentials; without them the assistant cannot answer.
- PNR validation is format-only — there is no live PNR status lookup.
- Image tickets are not supported (no OCR).
- Uploaded documents are only indexed after an admin approves them.

---

Built Oct–Nov 2026. LinkedIn: "RailVision AI (Backend)", Oct 2026 – Nov 2026.
