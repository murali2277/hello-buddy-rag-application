# hello buddy — Cybersecurity RAG Application

An intelligent fullstack cybersecurity teaching assistant querying 24 reference books in real time, powered by a FastAPI backend (Qdrant Cloud vector search + Google Gemini 2.5 LLM) and a Vite React JavaScript frontend featuring a 3D wizard interface.

---

## 📂 Project Structure

```
RAG_application/
├── data/                    # Data storage (git ignored)
│   ├── dataset/             # Raw PDF/TXT cybersecurity books
│   └── dataset_markdown/    # Converted Markdown archives (parsed via Docling)
├── scripts/                 # Ingestion and conversion scripts
│   ├── requirements.txt     # Python requirements for data scripts
│   ├── convert_books.py     # Batch converts PDFs to clean Markdown using Docling
│   ├── index_books.py       # Chunks Markdown, generates embeddings, uploads to Qdrant
│   └── query_books.py       # Terminal CLI helper to query Qdrant/Gemini
├── backend/                 # FastAPI server
│   ├── main.py              # API routes, CORS setup, and endpoint handlers
│   └── requirements.txt     # Backend-specific dependencies
├── frontend/                # Vite React JavaScript client
│   ├── src/                 # Client UI source code (App, components, assets)
│   └── package.json         # Frontend packages and scripts
├── logs/                    # Ingestion process logs (git ignored)
│   ├── conversion.log
│   └── indexing.log
├── .env                     # Local environment secrets (Qdrant & Gemini)
└── .gitignore               # Ignored files (secrets, venvs, logs, data)
```

---

## 🛠️ Getting Started

### 1. Set Up Environment Variables
Create a `.env` file in the root of the project:
```env
GEMINI_API_KEY=your_google_gemini_api_key
QDRANT_URL=your_qdrant_cluster_endpoint_url
QDRANT_API_KEY=your_qdrant_api_key
```

### 2. Ingest Reference Books

1. Place your PDF/TXT books in `data/dataset/`.
2. Set up virtual environment and dependencies for scripts:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r scripts/requirements.txt
   ```
3. Convert books to markdown:
   ```bash
   python scripts/convert_books.py
   ```
4. Embed and index documents into Qdrant Cloud:
   ```bash
   python scripts/index_books.py
   ```

### 3. Start the Backend API (FastAPI)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 4. Start the Frontend Workspace (React)
```bash
cd frontend
npm install
npm run dev
```

---

## 🌐 Deployment

* **Frontend**: Deploy `frontend/` folder directly to Vercel (set `VITE_API_URL` to your backend endpoint in Vercel settings).
* **Backend**: Deploy `backend/` folder directly to Render (set start command as `uvicorn main:app --host 0.0.0.0 --port $PORT`).
