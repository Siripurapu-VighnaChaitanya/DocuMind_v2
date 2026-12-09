<div align="center">

# 🧠 DocuMind AI

### **Drop Any File · Ask Anything · Study Smarter**

![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_DB-FF6F00?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLite-Async-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-LLM-F55036?style=for-the-badge)
![Gemini](https://img.shields.io/badge/Gemini-Vision_%26_Embeddings-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)

</div>

---

## ✨ Features

| Feature | What It Does |
| :--- | :--- |
| 📄 **Any Document** | Upload **PDF, DOCX, PPTX, TXT, PNG, JPG** |
| 💬 **Cited AI Chat** | Real-time streaming answers with exact page citations |
| 👁️ **Vision & OCR** | Reads diagrams, IDs & scanned PDFs automatically |
| 🎓 **Study AI Studio** | One-click **Summary**, **Notes**, **MCQs**, & **Interview Q&A** |

---

## ⚡ How It Works

```mermaid
flowchart LR
    A["📄 1. Upload File"] --> B["🧠 2. Extract & Index"]
    B --> C["💬 3. Ask Questions"]
    C --> D["✅ 4. Cited Answer + Study Quiz"]
```

---

## 📁 Project Layout

```text
DocuMind_AI/
├── backend/         # FastAPI, RAG, ChromaDB, SQLite, OCR & Vision
│   ├── app/
│   ├── .env.example # Copy to .env & add API keys
│   └── requirements.txt
├── frontend/        # React 19, Vite, Pure CSS & SVG Neural Hero
├── start.ps1        # Run both Backend + Frontend together
└── README.md
```

---

## 🚀 Quick Start

### 1. Add API Keys (`backend/.env`)

```powershell
cd backend
copy .env.example .env
```

```env
GROQ_API_KEY=your_groq_api_key_here
GOOGLE_API_KEY=your_google_api_key_here
LLM_MODEL=openai/gpt-oss-20b
EMBEDDING_MODEL=models/gemini-embedding-2
```

### 2. Install Once

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# Frontend
cd ..\frontend
npm install
```

### 3. Run Locally

```powershell
# From project root
.\start.ps1
```

- **App**: `http://localhost:5173`
- **API Docs**: `http://localhost:8000/docs`

---

## 📡 API Summary

| Method | Endpoint | Action |
| :--- | :--- | :--- |
| `POST` | `/api/upload` | Upload & index documents |
| `GET` / `DELETE` | `/api/documents` | List or remove documents |
| `POST` | `/api/chat` | Stream AI answer with sources (SSE) |
| `GET` / `DELETE` | `/api/chats` | Manage saved chat history |
| `GET` | `/api/summary/{id}` | Short & detailed summary |
| `GET` | `/api/notes/{id}` | Quick & revision notes |
| `POST` | `/api/mcq/{id}` | Interactive MCQ quiz |
| `POST` | `/api/interview/{id}` | Interview Q&A |
