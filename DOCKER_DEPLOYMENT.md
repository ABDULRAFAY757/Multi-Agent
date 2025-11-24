# Docker Deployment Guide for Multi-Agent Market Intelligence Platform

This guide covers deploying the Multi-Agent platform using Docker on AWS.

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Docker Testing](#local-docker-testing)
3. [AWS Deployment Options](#aws-deployment-options)
4. [Option 1: AWS ECS with Fargate (Recommended)](#option-1-aws-ecs-with-fargate-recommended)
5. [Option 2: AWS Elastic Beanstalk](#option-2-aws-elastic-beanstalk)
6. [Option 3: EC2 with Docker](#option-3-ec2-with-docker)
7. [Environment Variables](#environment-variables)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

- Docker installed locally
- Docker Compose installed
- AWS CLI configured (`aws configure`)
- AWS account with appropriate permissions
- API keys:
  - `OPENAI_API_KEY`
  - `NEWS_API_KEY`
  - `ALPHA_VANTAGE_KEY`

---

## Local Docker Testing

### 1. Create Environment File

Create a `.env` file in the project root:

```bash
OPENAI_API_KEY=your-openai-key
NEWS_API_KEY=your-news-api-key
ALPHA_VANTAGE_KEY=your-alpha-vantage-key
```

### 2. Build and Run

```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode
docker-compose up -d --build

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### 3. Access the Application

- **Frontend**: http://localhost
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## AWS Deployment Options

### Comparison

| Option | Complexity | Cost | Scalability | Best For |
|--------|-----------|------|-------------|----------|
| **ECS Fargate** | Medium | Medium-High | High | Production |
| **Elastic Beanstalk** | Low | Medium | Medium | Quick deployment |
| **EC2 + Docker** | High | Low-Medium | Medium | Full control |

---

## Option 1: AWS ECS with Fargate (Recommended)

This is the most scalable and modern approach for production.

### Step 1: Install AWS CLI and ECR Login

```bash
# Install AWS CLI (if not installed)
# Windows: Download from https://aws.amazon.com/cli/
# Or use: pip install awscli

# Configure AWS credentials
aws configure
```

### Step 2: Create AWS Resources

#### 2a. Create ECR Repositories

```bash
# Create repositories for backend and frontend
aws ecr create-repository --repository-name multiagent-backend --region us-east-1
aws ecr create-repository --repository-name multiagent-frontend --region us-east-1

# Note the repository URIs (you'll need them)
```

#### 2b. Create ECR Login Script

Create `scripts/ecr-login.ps1` (Windows) or `scripts/ecr-login.sh` (Linux/Mac):

**Windows (ecr-login.ps1):**
```powershell
$region = "us-east-1"
aws ecr get-login-password --region $region | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.$region.amazonaws.com
```

**Linux/Mac (ecr-login.sh):**
```bash
#!/bin/bash
REGION="us-east-1"
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com
chmod +x scripts/ecr-login.sh
```

### Step 3: Build and Push Docker Images

#### 3a. Build Production Images

```bash
# Login to ECR (run the script from Step 2b)
# Windows:
.\scripts\ecr-login.ps1

# Linux/Mac:
./scripts/ecr-login.sh

# Get your AWS account ID and region
$AWS_ACCOUNT_ID = (aws sts get-caller-identity --query Account --output text)
$REGION = "us-east-1"

# Build and tag backend
docker build -f backend/Dockerfile -t multiagent-backend:latest .
docker tag multiagent-backend:latest $AWS_ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/multiagent-backend:latest

# Build and tag frontend
docker build -f frontend/Dockerfile --build-arg VITE_API_BASE=/api -t multiagent-frontend:latest .
docker tag multiagent-frontend:latest $AWS_ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/multiagent-frontend:latest

# Push images
docker push $AWS_ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/multiagent-backend:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$REGION.amazonaws.com/multiagent-frontend:latest
```

#### 3b. Or Use the Provided Script

Create `scripts/build-and-push.ps1`:

```powershell
param(
    [string]$Region = "us-east-1",
    [string]$AccountId = ""
)

if ([string]::IsNullOrEmpty($AccountId)) {
    $AccountId = (aws sts get-caller-identity --query Account --output text)
}

Write-Host "Using Account ID: $AccountId" -ForegroundColor Green
Write-Host "Using Region: $Region" -ForegroundColor Green

# ECR Login
aws ecr get-login-password --region $Region | docker login --username AWS --password-stdin "$AccountId.dkr.ecr.$Region.amazonaws.com"

$BackendRepo = "$AccountId.dkr.ecr.$Region.amazonaws.com/multiagent-backend:latest"
$FrontendRepo = "$AccountId.dkr.ecr.$Region.amazonaws.com/multiagent-frontend:latest"

# Build Backend
Write-Host "Building backend..." -ForegroundColor Yellow
docker build -f backend/Dockerfile -t multiagent-backend:latest .
docker tag multiagent-backend:latest $BackendRepo
docker push $BackendRepo

# Build Frontend
Write-Host "Building frontend..." -ForegroundColor Yellow
docker build -f frontend/Dockerfile --build-arg VITE_API_BASE=/api -t multiagent-frontend:latest .
docker tag multiagent-frontend:latest $FrontendRepo
docker push $FrontendRepo

Write-Host "Done! Images pushed to ECR." -ForegroundColor Green
```

### Step 4: Create ECS Task Definitions

Create `aws/backend-task-definition.json`:

```json
{
  "family": "multiagent-backend",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/multiagent-backend:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "OPENAI_API_KEY",
          "value": "<YOUR_KEY>"
        },
        {
          "name": "NEWS_API_KEY",
          "value": "<YOUR_KEY>"
        },
        {
          "name": "ALPHA_VANTAGE_KEY",
          "value": "<YOUR_KEY>"
        },
        {
          "name": "HOST",
          "value": "0.0.0.0"
        },
        {
          "name": "PORT",
          "value": "8000"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/multiagent-backend",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": [
          "CMD-SHELL",
          "python -c \"import requests; requests.get('http://localhost:8000/api/health')\" || exit 1"
        ],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 40
      }
    }
  ]
}
```

Create `aws/frontend-task-definition.json`:

```json
{
  "family": "multiagent-frontend",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "containerDefinitions": [
    {
      "name": "frontend",
      "image": "<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/multiagent-frontend:latest",
      "portMappings": [
        {
          "containerPort": 80,
          "protocol": "tcp"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/multiagent-frontend",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

### Step 5: Create CloudFormation/Terraform or Use AWS Console

**Option A: Use AWS Console (Easier)**

1. Go to ECS Console
2. Create a new cluster (Fargate)
3. Create task definitions (upload JSON files)
4. Create services:
   - Backend service (target group on port 8000)
   - Frontend service (Application Load Balancer on port 80)
5. Set up Application Load Balancer to route:
   - `/api/*` → Backend service
   - `/*` → Frontend service

**Option B: Use Terraform/CloudFormation**

See `aws/cloudformation-stack.yml` or `aws/terraform/` for infrastructure as code.

---

## Option 2: AWS Elastic Beanstalk

Elastic Beanstalk supports Docker out of the box.

### Step 1: Create Dockerfile for EB

Create `Dockerfile.elasticbeanstalk`:

```dockerfile
# Multi-container Dockerfile for Elastic Beanstalk
# This uses docker-compose internally

FROM docker:latest
WORKDIR /app
COPY docker-compose.yml .
COPY . .
```

### Step 2: Create Dockerrun.aws.json

```json
{
  "AWSEBDockerrunVersion": 2,
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "<ECR_URI>/multiagent-backend:latest",
      "essential": true,
      "memory": 1024,
      "portMappings": [
        {
          "hostPort": 8000,
          "containerPort": 8000
        }
      ],
      "environment": [
        {
          "name": "OPENAI_API_KEY",
          "value": "<YOUR_KEY>"
        }
      ]
    },
    {
      "name": "frontend",
      "image": "<ECR_URI>/multiagent-frontend:latest",
      "essential": true,
      "memory": 512,
      "portMappings": [
        {
          "hostPort": 80,
          "containerPort": 80
        }
      ],
      "links": ["backend"]
    }
  ]
}
```

### Step 3: Deploy

```bash
# Install EB CLI
pip install awsebcli

# Initialize EB
eb init -p docker us-east-1

# Create environment
eb create multiagent-prod

# Deploy
eb deploy
```

---

## Option 3: EC2 with Docker

### Step 1: Launch EC2 Instance

- AMI: Amazon Linux 2023 or Ubuntu 22.04
- Instance Type: t3.medium or larger
- Security Group: Open ports 22 (SSH), 80 (HTTP), 443 (HTTPS)

### Step 2: Install Docker on EC2

```bash
# SSH into EC2
ssh -i your-key.pem ec2-user@your-instance-ip

# Install Docker
sudo yum update -y
sudo yum install docker -y
sudo service docker start
sudo usermod -a -G docker ec2-user

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### Step 3: Clone and Deploy

```bash
# Clone your repo (or upload files)
git clone your-repo-url
cd MultiAgent

# Create .env file
nano .env
# Add your API keys

# Pull from ECR or build locally
# (If images are in ECR, login first)
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com

# Update docker-compose.yml to use ECR images
# Then:
docker-compose up -d
```

---

## Environment Variables

### For Production (Use AWS Secrets Manager or Parameter Store)

Instead of hardcoding API keys:

```bash
# AWS Secrets Manager (Recommended)
aws secretsmanager create-secret \
  --name multiagent/api-keys \
  --secret-string '{"OPENAI_API_KEY":"...","NEWS_API_KEY":"...","ALPHA_VANTAGE_KEY":"..."}'

# Then reference in task definition
```

Or use AWS Systems Manager Parameter Store.

---

## Troubleshooting

### Docker Build Issues

```bash
# Clear Docker cache
docker system prune -a

# Rebuild without cache
docker-compose build --no-cache
```

### ECS Issues

- Check CloudWatch Logs
- Verify security groups allow traffic
- Check task definition environment variables
- Verify ECR image permissions

### Frontend Can't Connect to Backend

- Verify `/api` proxy configuration in nginx.conf
- Check backend service is healthy
- Verify CORS settings in FastAPI

---

## Next Steps

1. Set up CI/CD pipeline (GitHub Actions, CodePipeline)
2. Configure auto-scaling
3. Set up monitoring (CloudWatch, Datadog)
4. Configure SSL/TLS certificates (AWS Certificate Manager)
5. Set up custom domain
6. Enable CloudFront CDN for frontend

---

## Security Best Practices

1. ✅ Never commit API keys to git
2. ✅ Use AWS Secrets Manager for sensitive data
3. ✅ Enable VPC for ECS tasks
4. ✅ Use IAM roles (not access keys) where possible
5. ✅ Enable CloudWatch logging
6. ✅ Regularly update base images
7. ✅ Use HTTPS/TLS in production

---

## Cost Optimization

- Use Fargate Spot for non-production workloads
- Right-size your containers (CPU/memory)
- Enable auto-scaling to scale down during low usage
- Use CloudFront caching for frontend assets
- Consider Reserved Instances for EC2 approach

---

For questions or issues, check the logs:
```bash
docker-compose logs -f
```

