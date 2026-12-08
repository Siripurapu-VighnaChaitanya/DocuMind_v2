<div align="center">

# 🧠 DocuMind AI

### **Understand Every File — Chat, Cite & Study in Seconds**

![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_DB-FF6F00?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLite-Async-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-LLM-F55036?style=for-the-badge)
![Gemini](https://img.shields.io/badge/Gemini-Vision_%26_Embeddings-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)

</div>

---

## ✨ What It Does

| Feature | How It Helps |
| :--- | :--- |
| 📄 **Multi-Format Upload** | Drop **PDF, DOCX, PPTX, TXT, PNG, JPG** anywhere in the app |
| ⚡ **Streaming RAG Chat** | Real-time token streaming with page-level source citations |
| 👁️ **Vision & Scanned OCR** | Understands charts/diagrams via Gemini Vision + scanned PDFs via Tesseract |
| 🎓 **Study AI Studio** | One-click **Summary**, **Notes**, **Interactive Quiz (MCQs)**, and **Interview Q&A** |
| 🎨 **Kinetic UI** | Animated SVG Neural Brain Hero, glassmorphic workspace, Dark & Light themes |

---

## 🏗️ Architecture Overview

```mermaid
flowchart LR
    subgraph FE["Frontend (React 19 + Vite + Pure CSS)"]
        H["Hero Page (Neural SVG + Quick Drop)"]
        C["Chat Workspace (SSE Stream + GFM)"]
        S["Study AI Panel (Summary / Quiz / Notes)"]
    end

    subgraph API["Backend (FastAPI)"]
        R1["/api/upload & /api/documents"]
        R2["/api/chat & /api/chats"]
        R3["/api/summary, /mcq, /notes, /interview"]
    end

    subgraph AI["Storage & AI Engine"]
        P["PyMuPDF + OCR + Gemini Vision"]
        V["ChromaDB (Gemini Embeddings)"]
        DB["SQLite (Docs, Chunks, History)"]
        LLM["Groq LLM (Streaming & JSON)"]
    end

    H --> R1
    C --> R2
    S --> R3

    R1 --> P --> V
    P --> DB
    R2 --> V --> LLM
    R2 --> DB
    R3 --> DB --> LLM
```

---

## 🔄 How RAG Works (Under the Hood)

```mermaid
flowchart TD
    A["Upload File (PDF / DOCX / PPTX / Image)"] --> B{"Contains Selectable Text?"}
    B -- "Yes" --> C["Extract Text & Tables (PyMuPDF / python-docx / pptx)"]
    B -- "No / Scanned" --> D["Run Tesseract OCR"]
    A -- "Images / Diagrams" --> E["Analyze Visuals (Gemini Vision)"]
    C --> F["Smart Block Merge & Chunking"]
    D --> F
    E --> F
    F --> G["Embed & Store in ChromaDB + SQLite"]
    G --> H["Hybrid Retrieval (Compact / Leading Chunks + Vector Search)"]
    H --> I["Groq Streaming Answer + Verified Source Citations"]
```

---

## 💬 Live Chat Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as React Chat UI
    participant API as FastAPI (/api/chat)
    participant RAG as ChromaDB + SQLite
    participant LLM as Groq Stream

    User->>UI: Asks question + selected doc IDs
    UI->>API: POST /api/chat (SSE)
    API->>RAG: Retrieve balanced semantic + leading chunks
    RAG-->>API: Top chunks + page metadata
    API->>LLM: Stream prompt with history & context
    API-->>UI: event: sources (citations)
    loop Every Token
        LLM-->>API: token chunk
        API-->>UI: event: token
    end
    API->>API: Save message & sources to SQLite
    API-->>UI: event: done
```

---

## 📁 Project Structure

```text
DocuMind_AI/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS & lifespan
│   │   ├── config.py            # Env config (Pydantic Settings)
│   │   ├── database.py          # Async SQLite engine
│   │   ├── models/              # SQLAlchemy models & Pydantic schemas
│   │   ├── routers/             # documents.py, chat.py, study.py
│   │   ├── services/            # RAG, embeddings, vision, OCR, extraction
│   │   └── utils/               # File validation & chunking
│   ├── .env.example             # Safe template for API keys
│   ├── Procfile                 # Production start command
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # hero/, chat/, documents/, layout/, common/
│   │   ├── hooks/               # useChat, useDocuments, useTheme
│   │   ├── pages/               # HomePage & ChatPage
│   │   ├── services/api.js      # Axios + SSE fetch client
│   │   └── styles/              # tokens.css & animations.css
│   ├── vite.config.js           # Dev proxy (/api -> localhost:8000)
│   └── package.json
├── start.ps1                    # One-command local launcher (Windows)
└── README.md
```

---

## 🚀 Quick Start (Local)

### 1. Configure Keys (Never Commit `.env`!)

```powershell
cd backend
copy .env.example .env
```

Edit `backend/.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
GOOGLE_API_KEY=your_google_api_key_here
LLM_MODEL=openai/gpt-oss-20b
EMBEDDING_MODEL=models/gemini-embedding-2
```

### 2. Install Dependencies (First Time Only)

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# Frontend
cd ..\frontend
npm install
```

### 3. Run Both Servers Together

```powershell
# From project root
.\start.ps1
```

- **App**: `http://localhost:5173`
- **API Docs**: `http://localhost:8000/docs`

---

## 📡 API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/api/upload` | Upload & index one or more files |
| `GET` | `/api/documents` | List all uploaded documents |
| `DELETE` | `/api/documents/{id}` | Remove document, DB chunks & Chroma vectors |
| `POST` | `/api/chat` | Stream AI answer with citations (SSE) |
| `GET` | `/api/chats` | List saved chat sessions |
| `GET` | `/api/chats/{id}` | Load full chat conversation |
| `GET` | `/api/summary/{id}` | Generate short & detailed summary |
| `GET` | `/api/notes/{id}` | Generate quick & revision notes |
| `POST` | `/api/mcq/{id}` | Generate interactive MCQs |
| `POST` | `/api/interview/{id}` | Generate role-based interview Q&A |

---

## 🔒 Security Before Pushing to GitHub

`.gitignore` automatically excludes:
- `backend/.env` and all `*.env` files (only `.env.example` is tracked)
- `backend/.venv/`, `backend/database/`, `backend/uploads/`, `backend/vector_db/`
- `frontend/node_modules/` and `frontend/dist/`
