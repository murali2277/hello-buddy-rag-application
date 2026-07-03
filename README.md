# AegisReader: Enterprise Cybersecurity RAG-based Personal Knowledge Assistant

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0+-009688.svg?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19.0.0-61DAFB.svg?style=flat&logo=react&logoColor=white)](https://react.dev/)
[![Qdrant](https://img.shields.io/badge/Qdrant-Cloud--Vector--Store-red.svg?style=flat&logo=qdrant)](https://qdrant.tech/)
[![Google Gemini](https://img.shields.io/badge/Gemini-2.5--Flash-orange.svg?style=flat&logo=google&logoColor=white)](https://ai.google.dev/)

AegisReader is a production-grade, context-aware, and structurally grounded Retrieval-Augmented Generation (RAG) agent. It transforms offline cybersecurity reference libraries into an interactive, cited conversational expert system. It utilizes Docling for structural document processing, Qdrant Cloud for vector indexing, Google Gemini for language generation, FastAPI for server logic, and React for a dynamic, locked 3D user experience.

---

## Project Overview

### Problem Statement
Cybersecurity reference manuals, incident response playbooks, and compliance standards are dense, multi-hundred-page documents. During active incidents or audits, security practitioners cannot afford to manually skim manuals. Standard keyword-based indexers lack semantic comprehension of technical queries (e.g., matching "privilege escalation vector" with "SUID exploitation"). Conversely, out-of-the-box Large Language Models (LLMs) suffer from hallucinations and lack the authority of verified literature, making their suggestions unsafe for critical production decisions.

### Business Value
AegisReader bridges this gap by providing an **enterprise-grade personal expert**. It answers complex queries instantly with **zero hallucinations**, grounding all responses strictly inside the user's private library. It reduces incident investigation times from hours to seconds and provides auditors with instant, cited references to compliance frameworks.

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

AegisReader is structured as a decoupled, multi-tier system designed to separate heavy ingestion workloads from low-latency query traffic.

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
        Chunks -->|Gemini API text-embedding-004| Vectors[768d Vector Embeddings]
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
    API->>API: Generate query embedding using text-embedding-004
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

| Layer | Technology | Version | Selection Rationale |
| :--- | :--- | :--- | :--- |
| **Frontend** | React JS (Vite) | `19.2.7` | Fast virtual DOM reconciliation, rapid initial render times, and modular structure. |
| **3D Engine** | Spline React | `4.1.0` | Provides hardware-accelerated WebGL rendering directly into React components. |
| **Backend** | FastAPI | `0.109.0+` | Built on Starlette, provides fully asynchronous request handling, auto OpenAPI generation, and fast performance. |
| **Server** | Uvicorn | `0.22.0` | Asynchronous ASGI server for Python running at near-native speeds. |
| **Database** | Qdrant Cloud | `1.8.0` | Distributed cloud vector store supporting filtering by payload, fast cosine metrics, and managed scaling. |
| **LLM Engine** | Gemini 2.5 Flash | `2.5-flash` | Low latency, cost-efficient generation, context-window (1M+ tokens), and native integration. |
| **Parser** | Docling | `2.0.0` | Advanced PDF parser that preserves tables, bullet points, headers, and metadata tags during conversion. |
| **TTS Engine** | Web Speech API | Native | Client-side HTML5 Synthesis requiring no external network roundtrips, licensing, or fees. |
| **DevOps** | Docker / Compose | `24.0.0+` | Containerization ensuring identical environments between staging, development, and production. |

---

## Project Structure

```
RAG_application/
├── data/                               # Data persistence layer (git ignored)
│   ├── dataset/                        # Input storage for raw PDF/TXT books
│   └── dataset_markdown/               # Normalized Markdown documents parsed by Docling
├── scripts/                            # Data ingestion pipelines & scripts
│   ├── requirements.txt                # CLI dependencies (Docling, Qdrant, GenAI)
│   ├── convert_books.py                # Batch PDF conversion automation script
│   ├── index_books.py                  # Chunking, vector generation, and Qdrant ingestion
│   └── query_books.py                  # Terminal utility for direct pipeline testing
├── backend/                            # FastAPI Application
│   ├── main.py                         # API routing, CORS configurations, and runtime logic
│   └── requirements.txt                # Web server dependencies
├── frontend/                           # React Frontend Application
│   ├── src/                            # Source directory
│   │   ├── components/                 # Component tree
│   │   │   ├── ChatInterface.jsx       # Main RAG Workspace (Typewriter, Audio, Lock 3D)
│   │   │   ├── WelcomeSection.jsx      # Portal Welcome Screen (Grid statistics, styling)
│   │   │   └── GlowEffect.jsx          # Ambient light backdrops
│   │   ├── App.jsx                     # Layout co-ordinator and localStorage session tracker
│   │   ├── index.css                   # Global tokens, color design rules, keyframes
│   │   └── main.jsx                    # Presentation mounting node
│   ├── public/                         # Public asset directory
│   ├── vite.config.js                  # Frontend build configs
│   └── package.json                    # JS dependencies and build configurations
├── logs/                               # Log storage (git ignored)
│   ├── conversion.log                  # PDF converter tracking logs
│   └── indexing.log                    # Embedding generation and indexing trace logs
├── .env                                # Local secrets configuration file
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

AegisReader uses a vector database to manage high-dimensional document spaces.

### Schema: Cybersecurity Books Collection
- **Vector Dimension**: `3072` (using `text-embedding-004`)
- **Metric**: Cosine Similarity

### Payload Schema (ChromaDB / Qdrant Metadata)
```json
{
  "source": "Linux_Basics_for_Hackers_2nd_Edition.md",
  "headers": "Chapter 4: Basic Commands / File Manipulation",
  "text": "The SUID bit on files allows users to run an executable with permissions of the file owner..."
}
```

### Collection Indexes
Qdrant Cloud indexing automatically generates payload indexes on the `"source"` field to allow filtering results on specific books during semantic lookup.

---

## API Documentation

### `POST /api/query`
Resolves user queries against the indexed cybersecurity knowledge base.

- **Authentication**: None (configurable via API keys)
- **Rate Limit**: 30 requests / minute

#### Request Body
```json
{
  "query": "What are the common privileges escalation methods in Linux?",
  "results": 4
}
```

#### Successful Response (`200 OK`)
```json
{
  "answer": "SUID privilege escalation is a common method in Linux. It involves exploiting files with the Set Owner User ID permission bit set...",
  "citations": [
    {
      "source": "Linux_Basics_for_Hackers_2nd_Edition1.md"
    }
  ],
  "contexts": [
    {
      "text": "Context: Basic Linux Commands\n\nSUID permission bits allow execution...",
      "metadata": {
        "source": "Linux_Basics_for_Hackers_2nd_Edition1.md"
      }
    }
  ]
}
```

#### Error Response (`429 Too Many Requests`)
```json
{
  "detail": "Gemini Generation failed: 429 RESOURCE_EXHAUSTED. You exceeded your current quota."
}
```

---

## Security & Performance

### Inputs & CORS Security
- **CORS Handling**: Confined to local development origins (`http://localhost:5173`) to prevent raw cross-origin request injection.
- **Input Sanitization**: Raw string queries are validated via Pydantic model patterns. Frontend sanitizes text templates before passing them to the browser's `SpeechSynthesis` interface to prevent speech-injection anomalies.

### Performance Highlights
- **WebGL Interceptor**: Applied capturing listeners (`capture: true`) to lock mouse zoom and click-dragging on the Spline element, reducing canvas rendering calculations to minimal levels.
- **Lazy Initializers**: React states use functional initializers (`useState(() => localStorage.getItem('...'))`) to prevent duplicate DOM evaluations on page refresh.

---

## Installation

### Prerequisites
- Python `3.10` or higher
- Node.js `18.0.0` or higher
- Gemini API Key

### 1. Ingest Data locally
```bash
# Clone the repository
git clone https://github.com/murali2277/hello-buddy-rag-application.git
cd hello-buddy-rag-application

# Setup dependencies for data processing
python -m venv .venv
.venv\Scripts\activate
pip install -r scripts/requirements.txt

# Add variables to .env
echo GEMINI_API_KEY=your_key_here >> .env
echo QDRANT_URL=your_qdrant_url >> .env
echo QDRANT_API_KEY=your_qdrant_api_key >> .env

# Run conversion and indexing
python scripts/convert_books.py
python scripts/index_books.py
```

### 2. Launch Backend Server
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 3. Launch Frontend Client
```bash
cd ../frontend
npm install
npm run dev
```
Open your browser to `http://localhost:5173`.

---

## Environment Variables

| Variable | Description | Example | Required |
| :--- | :--- | :--- | :--- |
| `GEMINI_API_KEY` | Google GenAI access key | `AIzaSyBw...` | **Yes** |
| `QDRANT_URL` | Cloud Cluster URL Endpoint | `https://foo-bar.qdrant.io` | **Yes** |
| `QDRANT_API_KEY` | Access key for Qdrant Cloud | `xyz123...` | **Yes** |
| `VITE_API_URL` | Backend URL address for frontend build | `http://localhost:8000` | No |

---

## Testing

Execute backend routing and query unit tests:
```bash
cd backend
pip install pytest httpx
pytest -v
```

Execute frontend lint checks:
```bash
cd frontend
npm run lint
```

---

## Deployment

### Backend (Render Deployment)
Ensure your Web Service start command matches:
```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```
Make sure `GEMINI_API_KEY`, `QDRANT_URL`, and `QDRANT_API_KEY` are defined in the Render Environment Variables tab.

### Frontend (Vercel Deployment)
Add `VITE_API_URL` as a Vercel project environment variable pointing to your deployed Render API (e.g. `https://my-backend.onrender.com`). Run a clean Vercel deploy.

---

## Roadmap

- **Short-term**: Fix trackpad pinch zoom limits (Done), support persistent chat history on the UI (Done).
- **Mid-term**: Implement hybrid sparse-dense keywords parsing (BM25) to refine terminal syntax retrieval.
- **Long-term**: Expand Docling to read complex layout diagram metadata recursively.

---

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Authors
- **Murali** — Creator & Architecture Lead — [@murali2277](https://github.com/murali2277)
