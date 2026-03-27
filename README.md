# AI-Powered CV Screener

An end-to-end AI-powered CV screening tool built with **n8n**, **Docker Compose**, and **RAG (Retrieval-Augmented Generation)**. Generate realistic CVs, extract structured metadata with AI, index them into a vector store, and chat with the entire candidate database using natural language.

![n8n](https://img.shields.io/badge/n8n-Automation_Platform-ff6d5a)
![RAG](https://img.shields.io/badge/RAG-Vector_Search-purple)
![Gemini](https://img.shields.io/badge/Gemini-LLM_%2B_Embeddings-blue)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                  AI CV Screener — n8n Workflow Architecture           │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  WF 01: CV Generation                                                │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────────┐           │
│  │ Manual   │─>│ Code:    │─>│ Gemini    │─>│ Gotenberg│─> 30 PDFs │
│  │ Trigger  │  │ 30 CVs   │  │ LLM + Img │  │ HTML→PDF │           │
│  └──────────┘  └──────────┘  └───────────┘  └──────────┘           │
│                                                                      │
│  WF 02-1: AI Metadata Extraction                                     │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────────┐           │
│  │ Manual   │─>│ Read     │─>│ Gemini    │─>│ Save     │─> 30 JSONs│
│  │ Trigger  │  │ PDFs     │  │ Extract   │  │ Metadata │           │
│  └──────────┘  └──────────┘  └───────────┘  └──────────┘           │
│                                                                      │
│  WF 02: RAG Indexing                                                 │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────────┐           │
│  │ Manual   │─>│ Read PDFs│─>│ Read JSON │─>│ Chunk +  │─> Vector  │
│  │ Trigger  │  │ + Extract│  │ Metadata  │  │ Embed    │   Store   │
│  └──────────┘  └──────────┘  └───────────┘  └──────────┘           │
│                                                                      │
│  WF 03-1: Enhanced Chat (RAG + Metadata)                             │
│  ┌──────────┐  ┌──────────┐  ┌───────────┐  ┌──────────┐           │
│  │ n8n Chat │─>│ Load All │─>│ AI Agent  │─>│ Answer   │           │
│  │ Trigger  │  │ Metadata │  │ + Vector  │  │ +Sources │           │
│  └──────────┘  └──────────┘  │ Search    │  └──────────┘           │
│                               └───────────┘                         │
│  Sub-components:                                                     │
│  - LLM: Google Gemini 2.0 Flash                                     │
│  - Embeddings: Google gemini-embedding-001                           │
│  - Vector Store: n8n In-Memory Vector Store                          │
│  - Memory: Window Buffer (conversation history)                      │
│  - PDF Engine: Gotenberg (HTML → PDF)                                │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites
- **Docker** and **Docker Compose** installed
- **Google AI Studio API Key** (free): https://aistudio.google.com/apikey

### 1. Clone and Start

```bash
git clone <repo-url> ai-cv-screener
cd ai-cv-screener
docker-compose up -d
```

This starts:
- **n8n** at http://localhost:5678
- **Gotenberg** (PDF engine) at http://localhost:3000

### 2. Initial n8n Setup
1. Open http://localhost:5678
2. Create your n8n account (first-time only, local)
3. Go to **Settings → Credentials → Add Credential**
4. Add **Google Gemini (PaLM) API** with your API key

### 3. Import Workflows
Go to **Workflows → Import from File** and import these from the `n8n_workflows/` folder:

| Order | File | Workflow |
|-------|------|----------|
| 1 | `01 - CV Generation Pipeline.json` | Generate 30 realistic CV PDFs |
| 2 | `02-1 - AI Metadata Extraction (PDF → JSON).json` | AI-extract structured metadata from PDFs |
| 3 | `02 - RAG Ingestion Pipeline.json` | Index PDFs into vector store with metadata |
| 4 | `03-1 - AI CV Screener Chat Enhanced (RAG + Metadata).json` | Enhanced chat with metadata + vector search |

Optional:
| | `03 - AI CV Screener Chat.json` | Basic chat (vector search only, no metadata) |
| | `OPTIONAL - 04 - Recruiter View Builder (Structured CV Index).json` | Generate Excel index of all candidates |

### 4. Configure Credentials
After importing, open each workflow and:
1. Click on every **Google Gemini** / **Embeddings** node
2. Select your Google Gemini credential from the dropdown
3. Save the workflow (Ctrl+S)

### 5. Run the Pipeline

```
Step 1 → Workflow 01: Generate CVs
         Execute → generates 30 PDF CVs (~2-3 min)

Step 2 → Workflow 02-1: Extract Metadata
         Execute → Gemini reads each PDF and saves structured JSON (~1-2 min)

Step 3 → Workflow 02: Index into Vector Store
         Execute → chunks PDFs with metadata headers, embeds into vector store

Step 4 → Workflow 03-1: Chat
         Click "Chat" → ask questions about candidates
```

### 6. Sample Questions

| Question | What It Tests |
|----------|--------------|
| "Who has experience with Python?" | Skill-based filtering |
| "Find candidates in Paris with 10+ years experience" | Multi-criteria search |
| "Compare the top 3 candidates for a ML Engineer role" | Comparative analysis |
| "Who speaks both English and French?" | Language filtering |
| "List all candidates with AWS certifications" | Certification lookup |
| "Rank all candidates by years of experience" | Aggregation |
| "Find Python developers who don't know Java" | Exclusion query |
| "I need someone to build an AI web app. Recommend someone." | Reasoning query |
| "What are the most common skills across all candidates?" | Statistics |

---

## Workflow Details

### Workflow 01: CV Generation Pipeline
Generates 30 diverse, realistic CV PDFs with AI-generated text, profile photos, and structured layouts.

- **Manual Trigger** → starts the pipeline
- **Code Node** → generates structured candidate data (names, skills, experience, education from curated pools)
- **Loop** → processes one CV at a time
- **Google Gemini LLM** → generates professional summary and job achievements
- **Image Generation** → creates gender/ethnicity-appropriate headshot based on candidate name
- **Code Node** → formats as styled two-column HTML with sidebar (skills, languages, certs) and main area (summary, experience, education)
- **Gotenberg** → converts HTML to multi-page PDF
- **Write File** → saves to `/data/cvs/`

### Workflow 02-1: AI Metadata Extraction
Uses Gemini to extract structured metadata from each CV PDF into JSON files.

- **Read PDFs** → loads all PDFs from `/data/cvs/`
- **Extract Text** → extracts text content from each PDF
- **Gemini LLM Chain** → parses CV text and returns structured JSON:
  - `candidateName`, `role`, `experience`, `location`
  - `topSkills` (top 5), `languages`, `education`, `certifications`
- **Save JSON** → writes `CV_XX_Name_metadata.json` alongside each PDF

### Workflow 02: RAG Indexing Pipeline
Indexes CV text into a vector store with rich metadata headers on every chunk.

- **Read PDFs** → loads all PDFs from `/data/cvs/`
- **Extract Text** → extracts text from each PDF
- **Read AI Metadata** → reads the corresponding `_metadata.json` file (from Workflow 02-1)
- **Build Context-Rich Chunks** → splits text into 1200-char chunks with 300-char overlap, prepends identity header to every chunk:
  ```
  CANDIDATE: James Smith
  CV ID: CV_01_James_Smith
  FILE: CV_01_James_Smith.pdf
  ROLE: Software Engineer
  EXPERIENCE: 13 years
  LOCATION: Paris, France
  TOP SKILLS: Python, Flask, ML, Angular, Java
  LANGUAGES: Dutch (Fluent), English (Native)
  ```
- **In-Memory Vector Store** → embeds chunks with Google `gemini-embedding-001`

### Workflow 03-1: Enhanced Chat (RAG + Metadata)
Two-source chat: structured metadata index + semantic vector search.

- **Chat Trigger** → n8n's built-in chat UI
- **Load All Metadata** → reads all 30 `_metadata.json` files from disk
- **Format Candidate Index** → builds a structured database summary injected into the AI Agent's system prompt — the agent sees ALL candidates instantly
- **AI Agent** with:
  - **Gemini Chat Model** → generates answers
  - **CV Database Tool** → semantic vector store search for detailed info (achievements, project descriptions)
  - **Window Buffer Memory** → remembers last 10 messages for follow-up conversations
- **Dual data sources**: metadata index for quick lookups (name, skills, location) + vector store for deep text search

### Workflow 04: Recruiter View Builder (Optional)
Generates an Excel spreadsheet (`cv_index.xlsx`) with a structured overview of all candidates.

---

## Project Structure

```
ai-cv-screener/
├── docker-compose.yml                # n8n + Gotenberg containers
├── README.md                         # This file
├── setup_n8n.md                      # Detailed n8n setup guide
├── .gitignore
├── n8n_workflows/
│   ├── 01 - CV Generation Pipeline.json              # WF 01: Generate 30 CV PDFs
│   ├── 02-1 - AI Metadata Extraction.json             # WF 02-1: AI metadata extraction
│   ├── 02 - RAG Ingestion Pipeline.json               # WF 02: Index PDFs → vector store
│   ├── 03 - AI CV Screener Chat.json                  # WF 03: Basic chat (vector only)
│   ├── 03-1 - AI CV Screener Chat Enhanced.json       # WF 03-1: Enhanced chat (metadata + vector)
│   └── OPTIONAL - 04 - Recruiter View Builder.json    # WF 04: Excel index (optional)
└── cvs/                              # Generated output
    ├── CV_01_James_Smith.pdf         # 30 PDF CVs
    ├── CV_01_James_Smith_metadata.json  # 30 AI-extracted metadata JSONs
    ├── ...
    └── cv_index.xlsx                 # Structured Excel index (from WF 04)
```

---

## Technical Decisions

### Why n8n + Docker Compose?
- **Visual workflow builder** — see the entire RAG pipeline as a flow diagram
- **Built-in Chat Trigger** — no frontend to build
- **Native AI nodes** — Agent, Vector Store, Embeddings, LLM Chain are first-class
- **Portable** — `docker-compose up` and everything runs
- **Gotenberg** — reliable HTML-to-PDF conversion
- **Easy to extend** — add Slack/Teams integration, email alerts, scheduled re-indexing

### RAG Architecture
- **Dual retrieval**: structured metadata index (exact lookups) + vector store (semantic search)
- **AI-powered metadata extraction**: Gemini parses each CV into structured JSON — no fragile regex
- **Context-rich chunks**: every chunk carries candidate identity headers for reliable attribution
- **Chunking**: 1200 chars with 300 overlap for good context preservation
- **Embeddings**: Google `gemini-embedding-001`
- **Agent pattern**: AI Agent decides when to use the vector store for deeper info
- **Memory**: Window buffer (10 messages) for natural follow-up conversations

### CV Generation
- **30 diverse candidates** with realistic backgrounds
- **Curated data pools**: 50+ tech skills, 30+ companies, 20+ universities, 15+ job titles
- **International diversity**: candidates from Paris, Berlin, London, Mumbai, Toronto, etc.
- **AI-generated headshots**: gender and ethnicity matched to candidate name
- **Multi-page support**: CVs expand as needed, no artificial one-page limit

---

## Possible Improvements

### Retrieval & Search
1. **Hybrid Search**: Combine vector similarity with BM25 keyword search
2. **Reranking**: Add cross-encoder reranker after initial retrieval
3. **Persistent Vector Store**: Use Supabase (pgvector), Pinecone, or Qdrant instead of in-memory
4. **Graph RAG**: Knowledge graph of candidates, skills, and companies for relational queries

### Intelligence
5. **Candidate Ranking**: Score candidates against a job description automatically
6. **Bias Detection**: Flag potentially biased language in screening queries
7. **Multi-language CVs**: Support CVs in Spanish, German, French, etc.
8. **Fine-tuned Embeddings**: Domain-specific embedding model for HR/recruitment

### Production
9. **Authentication**: OAuth2 or API key auth for multi-tenant access
10. **Slack/Teams Bot**: Connect chat to Slack or Teams for recruiter-friendly access
11. **Webhook API**: Expose as REST API for integration with ATS (Applicant Tracking Systems)
12. **Scheduled Re-indexing**: Cron workflow to re-index when new CVs are added
13. **Observability**: Logging, tracing, and monitoring dashboards
14. **Streaming Responses**: Stream LLM output for better UX

---

## LLM Provider Options

| Provider | Model | Cost | Best For |
|----------|-------|------|----------|
| Google AI Studio | `gemini-2.0-flash` | Free (limited) | Development & demo |
| Google AI Studio | `gemini-2.5-pro` | Pay-per-use | Production accuracy |
| OpenRouter | Various free models | Free | Testing alternatives |
| OpenRouter | `gpt-4o-mini` | ~$0.15/1M tokens | Production alternative |

---

## License

MIT — Built as a technical demonstration for AI Automation Engineer assessment.
