# SARA —Situational Assessment & Response Agent

A conversational AI assistant for disaster preparedness, real-time safety guidance, and recovery support — focused on **Beirut, Lebanon**.

Built with FastAPI (Python) + React (TypeScript) + OpenAI GPT-4o with tool calling and streaming.

---

## Features

- **Conversational disaster assistant** for civilians and authorities
- **OpenAI GPT-4o** with function calling for real-time information
- **Web search** via Tavily API for current alerts, shelters, and news
- **SSE streaming** for real-time token-by-token response delivery
- **Live activity panel** showing what the AI is doing in real time
- **Confidence scoring** (0-100%) on every response
- **"Why this answer?"** reasoning transparency panel
- **Source cards** with credibility badges (official/humanitarian/news)
- **Emergency mode** with visual indicators for urgent situations
- **Session memory** within chats (no cross-chat leakage)
- **Chat persistence** in SQLite with full transcript storage
- **Chat history sidebar** with search, delete, and export
- **Safety disclaimers** and emergency contact numbers for Lebanon

## Architecture

```
┌─────────────────┐    SSE     ┌──────────────────────────────────┐
│  React Frontend │◄──────────►│  FastAPI Backend                 │
│  (Vite + TS)    │   REST     │                                  │
│                 │            │  ┌────────────┐ ┌──────────────┐ │
│ • ChatWindow    │            │  │ Orchestrator│ │ OpenAI API   │ │
│ • ActivityPanel │            │  │   Agent     │►│ (gpt-4o)     │ │
│ • ConfBadge     │            │  └─────┬──────┘ └──────────────┘ │
│ • Sources       │            │        │                          │
│ • Reasoning     │            │  ┌─────▼──────┐ ┌──────────────┐ │
│ • Sidebar       │            │  │ Tool Regist.│ │ Session Mem. │ │
└─────────────────┘            │  │ • web_search│ │ (in-memory)  │ │
                               │  │ • location  │ └──────────────┘ │
                               │  │ • time_now  │ ┌──────────────┐ │
                               │  │ • classify  │ │ SQLite Store │ │
                               │  │ • rank_src  │ │ (persistent) │ │
                               │  │ • rumor_chk │ └──────────────┘ │
                               │  └─────────────┘                  │
                               └──────────────────────────────────┘
```

## Quick Start

### Prerequisites
- Python 3.11+ (Anaconda recommended)
- Node.js 18+
- OpenAI API key
- Tavily API key (free at https://tavily.com — 1000 searches/month)

### 1. Environment Setup

```bash
# Activate conda environment
source C:/Users/shafi/anaconda3/Scripts/activate ai-agentic

# Or create a new one
conda create -n safeguard python=3.11
conda activate safeguard
```

### 2. Configure API Keys

Copy `.env.example` to `.env` in the project root:

```bash
cp .env.example .env
```

Edit `.env` with your keys:
```
OPENAI_API_KEY=sk-your-key-here
TAVILY_API_KEY=tvly-your-tavily-key-here
OPENAI_MODEL=gpt-4o
```

Also copy to backend:
```bash
cp .env backend/.env
```

### 3. Install Backend

```bash
cd backend
pip install -r requirements.txt
```

### 4. Install Frontend

```bash
cd frontend
npm install
```

### 5. Run

**Terminal 1 — Backend:**
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```

Open **http://localhost:5173** in your browser.

## Project Structure

```
websearch_demo/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Environment settings
│   │   ├── api/
│   │   │   ├── chat.py          # SSE streaming endpoint
│   │   │   └── chats.py         # REST chat history APIs
│   │   ├── llm/
│   │   │   ├── openai_client.py # Streaming + tool calling
│   │   │   └── prompts.py       # System prompt + schemas
│   │   ├── orchestrator/
│   │   │   ├── agent.py         # Main orchestration loop
│   │   │   └── state.py         # Request state tracking
│   │   ├── tools/
│   │   │   ├── registry.py      # Tool registration
│   │   │   ├── web_search.py    # Tavily web search
│   │   │   ├── user_location.py # Fixed Beirut location
│   │   │   ├── time_now.py      # Current Beirut time
│   │   │   ├── incident_classifier.py
│   │   │   ├── source_ranker.py
│   │   │   ├── response_mode.py
│   │   │   └── rumor_check.py
│   │   ├── memory/
│   │   │   └── session_memory.py
│   │   └── storage/
│   │       ├── database.py      # SQLite setup
│   │       ├── models.py        # Pydantic models
│   │       └── chat_store.py    # CRUD operations
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Main layout
│   │   ├── index.css            # Design system
│   │   ├── api/client.ts        # API + SSE helpers
│   │   ├── hooks/
│   │   │   ├── useChat.ts       # Chat state + streaming
│   │   │   └── useChatHistory.ts
│   │   ├── components/
│   │   │   ├── ChatWindow.tsx
│   │   │   ├── MessageBubble.tsx
│   │   │   ├── ChatInput.tsx
│   │   │   ├── ActivityPanel.tsx
│   │   │   ├── ReasoningSummary.tsx
│   │   │   ├── SourceCard.tsx
│   │   │   ├── ConfidenceBadge.tsx
│   │   │   ├── ChatHistorySidebar.tsx
│   │   │   ├── Disclaimer.tsx
│   │   │   └── EmergencyBanner.tsx
│   │   └── types/index.ts
│   └── package.json
├── .env
├── .env.example
└── README.md
```

## Tools

| Tool | Description |
|------|-------------|
| `web_search` | Tavily-powered real-time web search |
| `get_user_location` | Returns Beirut, LB (fixed for demo) |
| `get_current_time` | Current Beirut time (Asia/Beirut) |
| `classify_incident` | Categorizes hazard type + urgency |
| `rank_sources` | Ranks results by source credibility |
| `select_response_mode` | Determines emergency/prep/recovery mode |
| `check_rumor` | Verifies claims against search results |

## SSE Protocol

The `/api/chat` endpoint streams events:

| Event | Description |
|-------|-------------|
| `activity` | Live progress (e.g., "Searching the web") |
| `tool_call` | Tool invocation notification |
| `tool_result` | Tool execution result |
| `reasoning` | Structured "Why this answer" data |
| `sources` | Source references with credibility |
| `token` | Streamed response token |
| `confidence` | Final confidence score + reason |
| `chat_title` | Auto-generated chat title |
| `done` | Stream complete |

## Disclaimer

This is a **demo application** for research and educational purposes. It is **not** a production emergency system. Always follow official emergency instructions from local authorities.

**Lebanon Emergency Numbers:**
- Internal Security Forces: 112
- Civil Defense: 125
- Red Cross: 140
- Fire Department: 175
