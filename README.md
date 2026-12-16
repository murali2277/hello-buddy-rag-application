# hello buddy: Enterprise Cybersecurity RAG-based Personal Knowledge Assistant

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19.0.0-61DAFB.svg?style=flat&logo=react&logoColor=white)](https://react.dev/)
[![Qdrant](https://img.shields.io/badge/Qdrant-Cloud--Vector--Store-red.svg?style=flat&logo=qdrant)](https://qdrant.tech/)
[![Google Gemini](https://img.shields.io/badge/Gemini-2.5--Flash-orange.svg?style=flat&logo=google&logoColor=white)](https://ai.google.dev/)

hello buddy is a production-grade, context-aware, and structurally grounded Retrieval-Augmented Generation (RAG) agent. It transforms offline cybersecurity reference libraries into an interactive, cited conversational expert system. It utilizes Docling for structural document processing, Qdrant Cloud for vector indexing, Google Gemini for language generation, FastAPI for server logic, and React for a dynamic, locked 3D user experience.

---

## Project Overview

### Problem Statement
Cybersecurity reference manuals, incident response playbooks, and compliance standards are dense, multi-hundred-page documents. During active incidents or audits, security practitioners cannot afford to manually skim manuals. Standard keyword-based indexers lack semantic comprehension of technical queries (e.g., matching "privilege escalation vector" with "SUID exploitation"). Conversely, out-of-the-box Large Language Models (LLMs) suffer from hallucinations and lack the authority of verified literature, making their suggestions unsafe for critical production decisions.

### Business Value
hello buddy bridges this gap by providing an **enterprise-grade personal expert**. It answers complex queries instantly with **zero hallucinations**, grounding all responses strictly inside the user's private library. It reduces incident investigation times from hours to seconds and provides auditors with instant, cited references to compliance frameworks.

### Goals
- **High-Fidelity Extraction**: Retain structured elements like tables, header levels, and lists from scanned/complex PDF manuals.
- **Strict Grounding**: Force the generation engine to fail gracefully or stick strictly to verified books instead of hallucinating.
- **Accurate Citations**: Return precise source mappings, pointing to the exact book, section header, and snippet.
- **Fluid User Interface**: Render an immersive, high-performance UI featuring conversational controls, text-to-speech audio narration, and locked 3D visual feedback.

### Target Users
- **SOC Analysts**: Quickly check operational playbook guidelines.
- **Penetration Testers**: Reference exploit mitigation scripts and shell commands.
- **Compliance Auditors**: Match system logs with control standards.
- **Security Researchers**: Query dense technical manuals on OS internals and cryptography.

---

## Architecture

hello buddy is structured as a decoupled, multi-tier system designed to separate heavy ingestion workloads from low-latency query traffic.

### High-Level Architecture
The system consists of the following components:
1. **Data Ingestion Pipeline (Offline)**: Recursively parses PDFs, normalizes content to Markdown, generates high-density embeddings, and uploads to the cloud vector store.
2. **FastAPI Services Layer (Backend)**: Exposes endpoints for query routing, coordinates semantic search with Qdrant, builds system prompts, and handles connection pooling.
3. **React Client Application (Frontend)**: Interactive chat deck featuring inline citations, typewriter output, audio narration, and a fixed 3D backdrop.

### Component Diagram (Mermaid)
```mermaid
graph TB
    subgraph Data_Ingestion_Pipeline["1. Data Ingestion & Indexing Pipeline (Python Cli)"]
        PDFs[Raw PDF Books] -->|Docling Layout Engine| MD[Parsed Markdown Archive]
        MD -->|Header-Aware Splitter| Chunks[Text Chunks + Metadata]
        Chunks -->|Gemini API gemini-embedding-2| Vectors[3072d Vector Embeddings]
        Vectors -->|Batch Upload| Qdrant[(Qdrant Cloud Cluster)]
    end

    subgraph Service_Runtime_Layer["2. Backend API Services (FastAPI + Uvicorn)"]
        API[FastAPI Router] -->|Semantic Inversion| SearchService[Qdrant Search Service]
        SearchService -->|Vector Search| Qdrant
        Qdrant -->|Context Matches| SearchService
        SearchService -->|Passages + Source Metadata| PromptBuilder[Prompt Engineering Builder]
        PromptBuilder -->|Context-Rich System Prompt| LLMService[Gemini API Model Service]
        LLMService -->|Generate Content| GeminiServer[Gemini 2.5 Flash]
        GeminiServer -->|Synthesized Output| LLMService
    end

    subgraph Client_Presentation_Layer["3. UI Web Client (Vite React JS + Spline)"]
        UI[React Chat Workspace] -->|HTTP POST Query| API
        API -->|JSON ChatResponse| UI
        UI -->|Cleaned Text| TTS[Web Speech API SpeechSynthesis]
        UI -->|Interaction Events| SplineCanvas[Spline 3D Viewer]
    end
```

### Request-Response Sequence Diagram
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as React UI Client
    participant API as FastAPI Backend
    participant DB as Qdrant Cloud
    participant AI as Gemini 2.5 LLM

    User->>UI: Enter query: "How to configure SUID privilege escalation?"
    UI->>UI: Disable inputs & trigger loading indicator
    UI->>API: POST /api/query { query: "...", results: 4 }
    API->>API: Generate query embedding using gemini-embedding-2
    API->>DB: Search collection "cybersecurity_books" (limit=4)
    DB-->>API: Return top 4 matched chunks + metadata (filename, header)
    API->>API: Compile context texts & format sources
    API->>AI: Generate content (system instructions + prompt + context)
    AI-->>API: Return text response
    API-->>UI: Response JSON { answer: "...", citations: [...] }
    UI->>UI: Trigger SpeechSynthesis voice synthesis
    UI->>UI: Run Typewriter effect rendering output markdown
    UI->>User: Display cited output to user screen
```

---

## Tech Stack

> **Note on versions**: Python dependencies are intentionally unpinned in `requirements.txt` to stay on the latest stable releases. Versions shown below are the ranges observed in `package.json` / lockfiles at the time of writing.

| Layer | Technology | Version | Selection Rationale |
| :--- | :--- | :--- | :--- |
| **Frontend** | React (Vite) | `^19.2.7` | Fast virtual DOM reconciliation, rapid initial render times, and modular structure. |
| **Build Tool** | Vite | `^8.1.1` | Instant dev-server hot module replacement and optimized production bundling. |
| **3D Engine** | Spline React | `^4.1.0` | Provides hardware-accelerated WebGL rendering directly into React components. |
| **Backend** | FastAPI | unpinned (latest) | Built on Starlette, provides fully asynchronous request handling, auto OpenAPI generation, and fast performance. |
| **Server** | Uvicorn | unpinned (latest) | Asynchronous ASGI server for Python running at near-native speeds. |
| **Database** | Qdrant Cloud | managed | Distributed cloud vector store supporting filtering by payload, fast cosine metrics, and managed scaling. |
| **LLM Engine** | Gemini 2.5 Flash | `gemini-2.5-flash` | Low latency, cost-efficient generation, large context window, and native integration. |
| **Embeddings** | Gemini Embedding | `gemini-embedding-2` | 3072-dimension dense embeddings powering semantic similarity search in Qdrant. |
| **Parser** | Docling | unpinned (latest) | Advanced PDF parser that preserves tables, bullet points, headers, and metadata tags during conversion. |
| **TTS Engine** | Web Speech API | Native | Client-side HTML5 synthesis requiring no external network roundtrips, licensing, or fees. |
| **Web Server** | Nginx (alpine) | unpinned (latest) | Serves the static frontend bundle and supports SPA routing inside the container. |
| **DevOps** | Docker / Docker Compose | unpinned | Containerization ensuring identical environments between staging, development, and production. |
| **Orchestration** | Kubernetes (AWS EKS) | managed | Declarative deployments with AWS Load Balancer Controller ingress. See [`k8s/README.md`](k8s/README.md). |

---

## Project Structure

```
RAG_application/
├── data/                               # Data persistence layer (git ignored)
│   ├── dataset/                        # Input storage for raw PDF/TXT books (25 titles)
│   └── dataset_markdown/               # Normalized Markdown documents parsed by Docling (24 converted)
├── scripts/                            # Data ingestion pipelines & scripts
│   ├── requirements.txt                # CLI dependencies (Docling, Qdrant, GenAI)
│   ├── convert_books.py                # Batch PDF → Markdown conversion automation script
│   ├── index_books.py                  # Header-aware chunking, embedding, and Qdrant ingestion
│   └── query_books.py                  # Terminal utility for direct pipeline testing
├── backend/                            # FastAPI Application
│   ├── main.py                         # API routing, CORS configurations, and runtime logic
│   ├── requirements.txt                # Web server dependencies
│   ├── Dockerfile                      # Backend container image (python:3.11-slim)
│   ├── .env.example                    # Backend environment variable template
│   └── .env                            # Local secrets configuration file (git ignored)
├── frontend/                           # React Frontend Application
│   ├── src/                            # Source directory
│   │   ├── components/                 # Component tree
│   │   │   ├── ChatInterface.jsx       # Main RAG Workspace (Typewriter, Audio, Lock 3D)
│   │   │   ├── WelcomeSection.jsx      # Portal Welcome Screen (Grid statistics, styling)
│   │   │   └── GlowEffect.jsx          # Ambient light backdrops
│   │   ├── App.jsx                     # Layout co-ordinator and localStorage session tracker
│   │   ├── App.css                     # Component-level styles
│   │   ├── index.css                   # Global tokens, color design rules, keyframes
│   │   └── main.jsx                    # Presentation mounting node
│   ├── public/                         # Public asset directory
│   ├── dist/                           # Production build output (git ignored)
│   ├── Dockerfile                      # Multi-stage frontend image (Node build + Nginx serve)
│   ├── nginx.conf                      # Nginx SPA configuration for the container
│   ├── vite.config.js                  # Frontend build configs
│   ├── .env.example                    # Frontend environment variable template
│   ├── .env                            # Local VITE_API_URL (git ignored)
│   └── package.json                    # JS dependencies and build configurations
├── k8s/                                # AWS EKS deployment manifests
│   ├── namespace.yaml                  # `aegis-reader` Kubernetes namespace
│   ├── secrets.yaml                    # Base64-encoded API credentials
│   ├── backend-deployment.yaml         # Backend Deployment + probes + resources
│   ├── backend-service.yaml            # Backend ClusterIP Service
│   ├── frontend-deployment.yaml        # Frontend Deployment + probes + resources
│   ├── frontend-service.yaml           # Frontend ClusterIP Service
│   ├── ingress.yaml                    # ALB Ingress routing /api → backend, / → frontend
│   └── README.md                       # Step-by-step EKS deployment guide
├── logs/                               # Log storage (git ignored)
│   ├── conversion.log                  # PDF converter tracking logs
│   └── indexing.log                    # Embedding generation and indexing trace logs
└── README.md                           # Main documentation guide
```

---

## System Design

```
                     ┌────────────────────────┐
                     │      React Client      │
                     └───────────┬────────────┘
                                 │ HTTP POST
                                 ▼
                     ┌────────────────────────┐
                     │   FastAPI Web Router   │
                     └───────────┬────────────┘
                                 │
            ┌────────────────────┴────────────────────┐
            ▼                                         ▼
┌───────────────────────┐                 ┌───────────────────────┐
│  Embeddings Processor │                 │ Qdrant Vector Service │
└───────────┬───────────┘                 └───────────┬───────────┘
            │                                         │ Vector Cosine Check
            ▼                                         ▼
┌───────────────────────┐                 ┌───────────────────────┐
│   Google Gemini API   │                 │  Qdrant Cloud Cluster │
└───────────────────────┘                 └───────────────────────┘
```

- **Client Layer**: Uses Vite React to render the chat deck. The frontend utilizes standard layout configurations to position cards, scrolls, and forms asynchronously.
- **API Routing Layer**: FastAPI serves endpoints for query resolution. Pydantic schema enforcement ensures clean input types.
- **Business/Logic Layer**: Performs prompt template construction, handles token parameters, coordinates search metrics, and extracts inline citations.
- **Data Access Layer**: Abstracts connections to Qdrant Cloud. Integrates standard check actions to guarantee index availability.
- **Infrastructure Layer**: Managed as containers. Configuration endpoints are loaded dynamically from environment configurations.

---

## Design Patterns Used

1. **Strategy Pattern**: The chunking and embedding pipelines use abstract interfaces, allowing text embeddings to be swapped (e.g., from Gemini to local HuggingFace models) without altering the main indexing loop.
2. **Singleton Pattern**: The Qdrant client connection and Gemini API models initialize exactly once on backend startup, preserving socket pools across API calls.
3. **Clean Architecture / Decoupled Layers**: The codebase cleanly separates presentation (React), ingestion scripts (Python CLI), and routing (FastAPI).
4. **Observer Pattern (Typewriter Effect)**: React hook updates act as observer alerts to continuously scroll the viewport as tokens print, preventing vertical layouts from blocking content.

---

## Database Design (Vector Index)

hello buddy uses a vector database to manage high-dimensional document spaces.

### Schema: `cybersecurity_books` Collection
- **Vector Dimension**: `3072` (using `gemini-embedding-2`)
- **Metric**: Cosine Similarity
- **Current Corpus**: 24 converted books → 15,482 indexed chunks

### Payload Schema (Qdrant Metadata)
```json
{
  "source": "Linux_Basics_for_Hackers_2nd_Edition1.md",
  "headers": "Chapter 4: Basic Commands / File Manipulation",
  "text": "The SUID bit on files allows users to run an executable with permissions of the file owner..."
}
```

### Collection Indexes
Qdrant Cloud indexing automatically generates payload indexes on the `"source"` field to allow filtering results on specific books during semantic lookup.

---

## API Documentation

### `GET /api/health`
Checks that backend services and credentials are active.

#### Successful Response (`200 OK`)
```json
{
  "status": "healthy",
  "gemini_active": true,
  "qdrant_active": true
}
```

### `POST /api/query`
Resolves user queries against the indexed cybersecurity knowledge base.

- **Authentication**: None (backend reads credentials from environment variables)
- **Rate Limit**: None enforced by the app — upstream Gemini quota (HTTP `429`) may apply

#### Request Body
```json
{
  "query": "What are the common privilege escalation methods in Linux?",
  "results": 4
}
```

#### Successful Response (`200 OK`)
```json
{
  "answer": "SUID privilege escalation is a common method in Linux. It involves exploiting files with the Set Owner User ID permission bit set...",
  "citations": [
    {
      "source": "Linux_Basics_for_Hackers_2nd_Edition1.md",
      "headers": "Chapter 4: Basic Commands / File Manipulation"
    }
  ],
  "contexts": [
    {
      "text": "SUID permission bits allow execution with the file owner's privileges...",
      "source": "Linux_Basics_for_Hackers_2nd_Edition1.md",
      "headers": "Chapter 4: Basic Commands / File Manipulation"
    }
  ]
}
```

#### Error Responses
`503` — Services not configured (missing credentials):
```json
{
  "detail": "Services not configured. Verify GEMINI_API_KEY and QDRANT credentials in .env"
}
```

`404` — Collection not indexed:
```json
{
  "detail": "Qdrant collection 'cybersecurity_books' not found."
}
```

`400` — Embedding generation failed:
```json
{
  "detail": "Gemini embedding failed: <reason>"
}
```

`502` — LLM generation failed (e.g. upstream Gemini `429 RESOURCE_EXHAUSTED`):
```json
{
  "detail": "Gemini Generation failed: 429 RESOURCE_EXHAUSTED. You exceeded your current quota."
}
```

---

## Security & Performance

### Inputs & CORS Security
- **CORS Handling**: Currently permissive (`allow_origins=["*"]`) to support local development and multiple frontend hosts. For production, restrict this to your frontend origin (e.g. `http://localhost:5173` locally or your deployed domain) in `backend/main.py`.
- **Input Sanitization**: Raw string queries are validated via Pydantic model patterns. Frontend sanitizes text templates before passing them to the browser's `SpeechSynthesis` interface to prevent speech-injection anomalies.

### Performance Highlights
- **WebGL Interceptor**: Applied capturing listeners (`capture: true`) to lock mouse zoom and click-dragging on the Spline element, reducing canvas rendering calculations to minimal levels.
- **Lazy Initializers**: React states use functional initializers (`useState(() => localStorage.getItem('...'))`) to prevent duplicate DOM evaluations on page refresh.

---

## Installation

### Prerequisites
- Python `3.10` or higher
- Node.js `18.0.0` or higher
- [Ollama](https://ollama.com) with `qwen3.5:2b` and `qwen3-embedding:0.6b` downloaded
- A Qdrant server

### 1. Ingest Data locally
```bash
# Clone the repository
git clone https://github.com/murali2277/hello-buddy-rag-application.git
cd hello-buddy-rag-application

# Setup dependencies for data processing
python -m venv .venv
.venv\Scripts\activate
pip install -r scripts/requirements.txt

# Configure credentials from the backend template (also used by the CLI scripts)
copy backend\.env.example .env

# Run conversion and indexing
python scripts/convert_books.py
python scripts/index_books.py
```

> On Linux/macOS use `cp backend/.env.example .env`. Set `QDRANT_URL`, `QDRANT_API_KEY`, `LLM_URLS`, and `EMBED_URL` inside `.env` before indexing.

### 2. (Optional) Test the pipeline from the terminal
```bash
python scripts/query_books.py "How to configure SUID privilege escalation?" --results 4
```

### 3. Launch Backend Server
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn main:app --reload --port 8000
```

> The backend loads `.env` from the repository root and from its own `backend/` directory, so either location works.

### 4. Launch Frontend Client
```bash
cd ../frontend
npm install
copy .env.example .env
npm run dev
```
Open your browser to `http://localhost:5173`.

---

## Environment Variables

| Variable | Description | Example | Required |
| :--- | :--- | :--- | :--- |
| `QDRANT_URL` | Qdrant server address | `http://localhost:6333` | **Yes** |
| `QDRANT_API_KEY` | Access key for Qdrant | `xyz123...` | **Yes** |
| `COLLECTION_NAME` | Qdrant collection to use | `cybersecurity_books` | No |
| `LLM_URLS` | Ollama servers for answers, comma-separated. The first is used, the others are backups | `http://localhost:11434` | No |
| `LLM_MODEL` | Model that writes the answers | `qwen3.5:2b` | No |
| `LLM_CONTEXT` | LLM context size in tokens | `8192` | No |
| `LLM_MAX_TOKENS` | Longest answer in tokens | `800` | No |
| `LLM_TIMEOUT` | Seconds to wait for an LLM server before trying the next | `120` | No |
| `EMBED_URL` | Ollama server for embeddings | `http://localhost:11434` | No |
| `EMBED_MODEL` | Embedding model. After changing it, run `index_books.py --reset` | `qwen3-embedding:0.6b` | No |
| `EMBED_QUERY_PREFIX` | Instruction added to questions before embedding. Set it to empty for models that don't use one | see `backend/models.py` | No |
| `EMBED_TIMEOUT` | Seconds to wait for a batch of embeddings | `300` | No |
| `VITE_API_URL` | Backend URL address for frontend build | `http://localhost:8000` | No |

---

## Testing

Backend unit tests are not yet included in this repository. In the meantime, validate the backend interactively with `scripts/query_books.py` (exercises embedding, Qdrant retrieval, and Gemini generation) and the `/api/health` endpoint.

Execute frontend lint checks (Oxlint):
```bash
cd frontend
npm run lint
```

---

## Deployment

### Docker (Local / Registry)
```bash
# Backend
docker build -t hello-buddy-backend ./backend

# Frontend (VITE_API_URL is baked in at build time)
docker build --build-arg VITE_API_URL="http://localhost:8000" -t hello-buddy-frontend ./frontend
```

### Backend (Render Deployment)
Ensure your Web Service start command matches either of:
```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```
or (equivalent — `main.py` reads `PORT` and disables reload when `RENDER` is set):
```bash
python main.py
```
Make sure `GEMINI_API_KEY`, `QDRANT_URL`, and `QDRANT_API_KEY` are defined in the Render Environment Variables tab.

### Frontend (Vercel Deployment)
Add `VITE_API_URL` as a Vercel project environment variable pointing to your deployed Render API (e.g. `https://my-backend.onrender.com`). Run a clean Vercel deploy.

### Kubernetes (AWS EKS)
For a production cluster deployment using the AWS Load Balancer Controller, follow the step-by-step guide in [`k8s/README.md`](k8s/README.md). It covers ECR repository creation, image builds, secrets encoding, and ALB Ingress routing (`/api` → backend, `/` → frontend).

---

## Roadmap

- **Short-term**: Fix trackpad pinch zoom limits (Done); persist chat history across page refreshes (currently kept in React state, lost on refresh).
- **Mid-term**: Implement hybrid sparse-dense keyword parsing (BM25) to refine terminal syntax retrieval; add automated backend unit tests (pytest).
- **Long-term**: Expand Docling to read complex layout diagram metadata recursively.

---

## License
This project is licensed under the MIT License. Note: the repository does not yet contain a `LICENSE` file — it should be added to the repository root before formal distribution. Badge: [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## Authors
- **Murali** — Creator & Architecture Lead — [@murali2277](https://github.com/murali2277)
