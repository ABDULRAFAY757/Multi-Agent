# Multi-Agent Market Intelligence Platform

Enterprise-grade orchestration system that combines market research, real-time news sentiment, and stock analytics. The project ships with a FastAPI backend, the reusable agent framework, and a modern React/Vite frontend.

## Project Structure

- `backend/app/agents.py` – Core agent implementations and CLI fallback
- `backend/app/main.py` – FastAPI application exposing the orchestrator as REST endpoints
- `backend/tests` – Minimal test suite (FastAPI health checks)
- `frontend` – Vite + React dashboard for interacting with the system
- `Agent.py` – Compatibility wrapper for running the legacy CLI version

## Prerequisites

- Python 3.10+
- Node.js 18+
- Valid API keys (set as environment variables or edit `Config` in `backend/app/agents.py`)

## Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

### Running Tests

```bash
cd backend
pytest
```

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Create a `.env` file in `frontend/` if you need to override the API base:

```
VITE_API_BASE=http://localhost:8000/api
```

## CLI Usage

The legacy CLI experience is still available:

```bash
python Agent.py
```

## Docker Deployment

### Quick Start with Docker

1. Create a `.env` file with your API keys:
   ```
   OPENAI_API_KEY=your-key
   NEWS_API_KEY=your-key
   ALPHA_VANTAGE_KEY=your-key
   ```

2. Build and run with Docker Compose:
   ```bash
   docker-compose up --build
   ```

3. Access the application:
   - Frontend: http://localhost
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

See `QUICK_START_DOCKER.md` for detailed Docker instructions.

### AWS Deployment

For deploying to AWS (ECS, Elastic Beanstalk, or EC2), see `DOCKER_DEPLOYMENT.md` for comprehensive deployment guide.

Quick AWS deployment:
```bash
# Build and push to ECR
.\scripts\build-and-push.ps1 -Region us-east-1

# Then follow instructions in DOCKER_DEPLOYMENT.md
```

## Deployment Notes

- Configure API keys via environment variables (`OPENAI_API_KEY`, `NEWS_API_KEY`, `ALPHA_VANTAGE_KEY`).
- For production, disable FastAPI `reload` and front a WSGI/ASGI server (e.g., Uvicorn + Nginx).
- Build the frontend with `npm run build` and serve the `frontend/dist` directory from your preferred CDN or web server.
- **Use Docker** for production deployment (recommended). See `DOCKER_DEPLOYMENT.md` for AWS deployment options.

