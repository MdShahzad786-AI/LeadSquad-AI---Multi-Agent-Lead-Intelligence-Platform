# LeadSquad AI — Multi-Agent Business Lead Intelligence & Sales Automation

LeadSquad AI is a full-stack, multi-agent AI B2B prospecting platform designed for web development, SEO, and digital marketing agencies. It automates local business discovery, website verification, technical performance/SEO auditing, explainable lead scoring, and human-approved personalized outreach.

---

## Key Highlights

- **9 Specialized AI Agents (`agents/`):** Modular Python agents coordinated via an orchestrated state-machine pipeline (`workflows/pipeline.py`).
- **Dual-Mode Operation:**
  - **Free Demo Mode (Zero-Key):** Uses OpenStreetMap Nominatim + public web search (`tools/free_search.py`) with automatic fallback so visitors and recruiters can test without API keys.
  - **Agency Workspace (Login + BYOK):** Authenticated agencies can save their own Google Places, OpenAI, and PageSpeed API keys (`PUT /api/settings/keys`) and sync drafts to Gmail.
- **Human-in-the-Loop (HITL) Safety Gate:** Outreach drafts are never auto-generated or sent without explicit human lead approval in the CRM.
- **Real Website & SEO Diagnostics:** Probes live HTTP status, SSL, mobile viewport, meta tags, H1s, schema markup, sitemaps, Core Web Vitals, and extracts public contact emails (`tools/website_crawler.py`).
- **Follow-up Cadence Manager:** Tracks up to 2 contextual follow-ups and halts automatically upon replies or opt-outs.

---

## Multi-Agent Architecture

| Agent | Module | Responsibility |
| :--- | :--- | :--- |
| **Lead Discovery Agent** | `agents/discovery_agent.py` | Discovers businesses by niche, location, and optional filters |
| **Website Verification Agent** | `agents/website_verification_agent.py` | Verifies live HTTP availability, redirects, SSL, and latency |
| **Business Classification Agent** | `agents/classification_agent.py` | Classifies leads into Category A (No Website), B (Needs Improvement), C |
| **Website Audit Agent** | `agents/website_audit_agent.py` | Runs PageSpeed & HTML checks for SEO, mobile, and conversion gaps |
| **AI Qualification Agent** | `agents/qualification_agent.py` | Assesses service fit and writes evidence-backed qualification reasons |
| **Lead Scoring Agent** | `agents/scoring_agent.py` | Calculates explainable `0–100` scores and priority tiers |
| **Personalized Email Agent** | `agents/email_agent.py` | Crafts tailored outreach drafts via OpenAI or grounded templates |
| **Follow-up Management Agent** | `agents/followup_agent.py` | Schedules up to 2 non-repetitive follow-ups with opt-out safety |
| **AI Operator Assistant** | `agents/chat_agent.py` | Natural-language CRM queries, exports, and gated command execution |

---

## Tech Stack

- **Frontend:** React 19, Vite, Lucide Icons, Custom CSS Design System (Black, White & Blue)
- **Backend:** FastAPI, Uvicorn, Pydantic, SQLAlchemy ORM, SQLite
- **Testing:** Pytest (33 unit & integration tests)

---

## Local Development

### 1. Backend Setup
```bash
python -m venv venv
# Windows: .\venv\Scripts\activate  |  macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) (API docs at [http://localhost:8000/docs](http://localhost:8000/docs)).

### 3. Run Tests
```bash
pytest -v
```

---

## One-Click Deployment (Render)

This repository includes `render.yaml` and production static serving in `api/main.py` (`/` serves the built React app from `frontend/dist/`).

1. Push this repository to GitHub.
2. On [Render](https://render.com), click **New +** -> **Blueprint** (or **Web Service**) and connect your GitHub repository.
3. Render automatically installs Python + Node dependencies, builds `frontend/dist/`, and launches FastAPI on `$PORT`.
