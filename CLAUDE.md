# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **fullstack conversational AI research application** built with React frontend and LangGraph backend. The agent performs comprehensive research by generating search queries, web searching with Google Search API, reflecting on results, and providing cited answers using Google Gemini models.

## Development Commands

### Environment Setup
```bash
# Backend dependencies
cd backend
pip install .

# Frontend dependencies
cd frontend
npm install

# Environment variables (required)
cd backend
# Create .env file with: GEMINI_API_KEY="YOUR_ACTUAL_API_KEY"
```

### Development Servers
```bash
# Start both frontend and backend (recommended)
make dev

# Or start separately:
make dev-backend    # Backend: http://127.0.0.1:2024 (LangGraph UI available)
make dev-frontend   # Frontend: http://localhost:5173
```

### Testing & CLI
```bash
# Quick CLI testing of the agent
cd backend
python examples/cli_research.py "What are the latest trends in renewable energy?"

# Backend tests (requires uv)
cd backend
make test                    # Run unit tests
make test_watch             # Run tests in watch mode
make test TEST_FILE=tests/unit_tests/test_file.py  # Run specific test file
```

### Code Quality
```bash
# Frontend linting
cd frontend && npm run lint

# Backend linting and formatting (uses make commands)
cd backend && make lint          # Run ruff + mypy + format check
cd backend && make format        # Auto-format code with ruff

# Individual backend tools
cd backend && ruff check .       # Linting
cd backend && ruff format .      # Formatting
cd backend && mypy src/          # Type checking
```

### Build & Deploy
```bash
# Frontend build
cd frontend && npm run build

# Production Docker
docker build -t gemini-fullstack-langgraph -f Dockerfile .
docker-compose up  # Requires GEMINI_API_KEY and LANGSMITH_API_KEY
```

## Architecture Overview

### Core Components

**LangGraph Agent Flow** (`backend/src/agent/graph.py`):
1. **Query Generation** - Creates optimized search queries using Gemini
2. **Web Research** - Executes searches via Google Search API in parallel
3. **Reflection** - Analyzes results for knowledge gaps using reasoning model
4. **Iterative Refinement** - Generates follow-up queries (configurable loops)
5. **Finalization** - Synthesizes answer with citations

**State Management** (`backend/src/agent/state.py`):
- `OverallState` - Main orchestrator state
- `QueryGenerationState` - Search query generation
- `ReflectionState` - Knowledge gap analysis
- `WebSearchState` - Individual web search execution

**Frontend Architecture** (`frontend/src/App.tsx`):
- Uses LangGraph SDK's `useStream` hook for real-time updates
- Components: `ActivityTimeline`, `ChatMessagesView`, `InputForm`, `WelcomeScreen`
- API URLs: dev (`localhost:2024`) vs production (`localhost:8123`)

### Key Configuration

**LangGraph Config** (`backend/langgraph.json`):
- Graph entry: `./src/agent/graph.py:graph`
- HTTP app: `./src/agent/app.py:app`
- Environment: `.env`

**Agent Configuration** (`backend/src/agent/configuration.py`):
- Configurable models (query generator, reflection, answer)
- Adjustable research loops and query counts
- Customizable search parameters

## Important Patterns

### Structured LLM Outputs
The agent uses `llm.with_structured_output(Schema)` pattern extensively:
- `SearchQueryList` for query generation results
- `Reflection` for knowledge gap analysis
- Ensures type-safe, parseable responses from Gemini models

### Parallel Execution
Web searches run in parallel using LangGraph's `Send` mechanism:
- Multiple queries executed simultaneously
- Results collected and aggregated for reflection phase

### Citation System
- URL resolution and shortening for token efficiency
- Citation markers inserted into generated text
- Source deduplication in final output

### Environment Configuration
- Development: Backend serves API at `:2024`, frontend at `:5173`
- Production: Combined server at `:8123` via Docker
- Redis required for streaming, PostgreSQL for persistence in production
- Required environment variables: `GEMINI_API_KEY` (backend/.env)
- Optional: `LANGSMITH_API_KEY` for production tracing

## File Locations

**Core Agent Logic:**
- `backend/src/agent/graph.py` - Main workflow definition
- `backend/src/agent/state.py` - State schemas
- `backend/src/agent/prompts.py` - AI prompt templates
- `backend/src/agent/tools_and_schemas.py` - Tool schemas
- `backend/src/agent/utils.py` - Helper functions

**Frontend Components:**
- `frontend/src/App.tsx` - Main application with LangGraph SDK
- `frontend/src/components/` - UI components

**Configuration:**
- `backend/langgraph.json` - LangGraph project config
- `backend/.env` - Environment variables (API keys)
- `docker-compose.yml` - Production deployment