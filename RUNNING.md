Run frontend and backend separately for local development

Backend (FastAPI + Uvicorn):

1. Activate the Python virtualenv at the project root:

```powershell
& .venv\Scripts\Activate.ps1
```

2. Install backend deps (only needed once):

```powershell
pip install -r apps/backend/requirements.txt
```

3. Run the backend dev server (port 8000):

```powershell
cd apps/backend
npm run dev
# or
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Frontend (Next.js):

1. Install dependencies (only needed once):

```bash
cd apps/frontend
npm install
```

2. Start frontend dev server (port 3000):

```bash
cd apps/frontend
npm run dev
```

Environment variables:

- The frontend reads `NEXT_PUBLIC_API_URL` to know where the backend is. By default the repo root `.env` and `apps/frontend/.env.local` set it to `http://localhost:8000`.
- The backend loads environment variables from the repo root `.env` and `apps/backend/.env` if present.

CORS:

- The backend currently allows `http://localhost:3000` and `http://127.0.0.1:3000`.
- To expose the API to other origins, update `apps/backend/src/api/routes.py` in `configure_cors`.
