# Deploy backend to Fly.io

Follow these steps from your local machine to deploy the backend at `apps/backend` to Fly.io.

Prerequisites
- Docker installed and running
- `flyctl` installed and logged in
- Your repo is available locally and up-to-date

1. Build and test locally

```bash
cd apps/backend
pip install -r requirements.txt
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
# verify: curl http://127.0.0.1:8000/health
```

2. Create or reuse a Fly app

```bash
cd apps/backend
flyctl auth login
flyctl launch --name ai-chat-backend --dockerfile Dockerfile
```

Notes:
- `flyctl launch` will interactively create `fly.toml`. If you already have the provided `fly.toml`, pass `--no-deploy` to skip interactive prompts.

3. Set required secrets (example)

```bash
flyctl secrets set OPENAI_API_KEY=sk_xxx
flyctl secrets set DATABASE_URL=postgres://user:pass@host:5432/dbname
flyctl secrets set REDIS_URL=redis://:password@host:port
```

4. Deploy

```bash
flyctl deploy
```

5. Verify

```bash
flyctl status
flyctl logs
curl https://<your-fly-app>.fly.dev/health
curl -X POST https://<your-fly-app>.fly.dev/api/chat -H "Content-Type: application/json" -d '{"message":"What is Python?"}'
```

Troubleshooting
- If the app fails to start, inspect `flyctl logs` for full tracebacks.
- Ensure secrets are set correctly; missing `OPENAI_API_KEY` will cause the assistant to fallback to local handlers.
