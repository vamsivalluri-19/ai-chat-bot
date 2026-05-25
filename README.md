# AI Chatbot Platform

A production-grade multi-agent AI chatbot platform built with LangGraph, FastAPI, and Next.js. Features autonomous agents for research, coding, data analysis, and more.

## Architecture Overview

### Core Applications
- **Frontend** (Next.js): Chat UI, sidebar, markdown rendering, real-time updates
- **Backend** (FastAPI): API server, LangGraph workflows, LLM integration
- **Services**: Specialized microservices for individual agents

### Key Components
- **Agents**: LangGraph-based workflows (research, coding, data analysis)
- **RAG**: Document ingestion, vector storage, semantic retrieval
- **Auth**: JWT/OAuth, RBAC
- **Billing**: Stripe integration, token usage tracking
- **Real-time**: WebSocket/SSE for streaming responses
- **Tools**: Extensible tool-calling ecosystem

## Project Structure

```
├── apps/
│   ├── frontend/        # Next.js web UI
│   └── backend/         # FastAPI server
├── services/            # Microservices (agents)
├── shared/              # Shared types & config
├── databases/           # PostgreSQL & Redis
├── infra/               # K8s & Docker configs
├── tests/               # Unit & E2E tests
└── docs/                # Documentation
```

## Getting Started

### Prerequisites
- Node.js 18+
- Python 3.10+
- Docker & Docker Compose
- PostgreSQL
- Redis

### Installation

1. Clone the repository:
```bash
git clone <repo>
cd ai-chat-bot
```

2. Install dependencies:
```bash
npm install  # Root monorepo
cd apps/frontend && npm install
cd ../backend && pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys and configs
```

4. Start local services:
```bash
docker-compose up -d
```

5. Run database migrations:
```bash
cd apps/backend
alembic upgrade head
```

6. Start development servers:
```bash
# Terminal 1: Frontend
cd apps/frontend
npm run dev

# Terminal 2: Backend
cd apps/backend
python -m uvicorn src.main:app --reload
```

## API Routes

- `/auth` - Authentication & authorization
- `/chat` - Chat messages & history
- `/agents` - Agent management
- `/rag` - Document retrieval & indexing
- `/billing` - Usage & pricing

## Testing

```bash
# Unit tests
npm run test:unit

# E2E tests
npm run test:e2e

# All tests
npm run test
```

## Deployment

### Docker
```bash
docker build -f apps/backend/Dockerfile -t ai-chatbot-backend .
docker build -f apps/frontend/Dockerfile -t ai-chatbot-frontend .
```

### Kubernetes
```bash
kubectl apply -f infra/k8s/
```

## Contributing

See [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) for guidelines.

## License

MIT
