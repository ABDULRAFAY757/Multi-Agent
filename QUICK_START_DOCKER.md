# Quick Start: Docker Setup for Multi-Agent Platform

This is a quick guide to get your Multi-Agent platform running with Docker locally.

## Prerequisites

- Docker Desktop installed ([Download here](https://www.docker.com/products/docker-desktop))
- Docker Compose (included with Docker Desktop)
- API keys ready:
  - `OPENAI_API_KEY`
  - `NEWS_API_KEY`
  - `ALPHA_VANTAGE_KEY`

## Step 1: Create Environment File

Create a `.env` file in the project root:

```bash
# .env file
OPENAI_API_KEY=your-openai-api-key-here
NEWS_API_KEY=your-news-api-key-here
ALPHA_VANTAGE_KEY=your-alpha-vantage-key-here
```

**⚠️ Important:** Add `.env` to `.gitignore` to keep your keys safe!

## Step 2: Build and Run

### Option A: Docker Compose (Recommended)

```bash
# Build and start all services
docker-compose up --build

# Or run in background (detached mode)
docker-compose up -d --build

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Option B: Docker Run (Individual Containers)

```bash
# Build backend
docker build -f backend/Dockerfile -t multiagent-backend .

# Build frontend
docker build -f frontend/Dockerfile --build-arg VITE_API_BASE=/api -t multiagent-frontend .

# Run backend
docker run -d \
  --name backend \
  -p 8000:8000 \
  -e OPENAI_API_KEY=your-key \
  -e NEWS_API_KEY=your-key \
  -e ALPHA_VANTAGE_KEY=your-key \
  multiagent-backend

# Run frontend (requires backend network)
docker network create multiagent-network
docker run -d \
  --name frontend \
  -p 80:80 \
  --network multiagent-network \
  multiagent-frontend
```

## Step 3: Access the Application

After running `docker-compose up`, access:

- **Frontend UI**: http://localhost
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

## Troubleshooting

### Port Already in Use

If port 80 or 8000 is already in use:

1. Edit `docker-compose.yml` and change ports:
   ```yaml
   frontend:
     ports:
       - "8080:80"  # Changed from 80:80
   
   backend:
     ports:
       - "8001:8000"  # Changed from 8000:8000
   ```

2. Or stop the conflicting service.

### Container Won't Start

```bash
# Check logs
docker-compose logs backend
docker-compose logs frontend

# Rebuild without cache
docker-compose build --no-cache

# Remove and recreate containers
docker-compose down -v
docker-compose up --build
```

### Frontend Can't Connect to Backend

1. Check if backend is running: `docker-compose ps`
2. Check backend logs: `docker-compose logs backend`
3. Verify nginx proxy config in `frontend/nginx.conf`

### API Keys Not Working

1. Verify `.env` file exists in project root
2. Check environment variables in container:
   ```bash
   docker-compose exec backend env | grep API_KEY
   ```
3. Make sure keys are correct (no extra spaces)

## Next Steps

Once Docker is working locally:

1. **Test the application** thoroughly
2. **Review `DOCKER_DEPLOYMENT.md`** for AWS deployment
3. **Push to AWS ECR** using `scripts/build-and-push.ps1`
4. **Deploy to AWS ECS** using the task definitions

## Useful Commands

```bash
# View running containers
docker-compose ps

# View logs for specific service
docker-compose logs -f backend
docker-compose logs -f frontend

# Execute command in container
docker-compose exec backend python -c "import requests; print('OK')"
docker-compose exec frontend ls -la /usr/share/nginx/html

# Restart a specific service
docker-compose restart backend

# Stop all services
docker-compose down

# Stop and remove volumes (fresh start)
docker-compose down -v

# Rebuild specific service
docker-compose build backend
docker-compose up -d backend

# Check resource usage
docker stats
```

## Production Considerations

For production deployment:

1. **Never** use `.env` file in production (use AWS Secrets Manager)
2. Use multi-stage builds (already configured)
3. Set up health checks (already configured)
4. Configure proper logging
5. Set up monitoring and alerts
6. Use HTTPS/TLS certificates
7. Configure auto-scaling

See `DOCKER_DEPLOYMENT.md` for detailed AWS deployment instructions.

