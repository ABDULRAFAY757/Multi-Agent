# Build and Push Docker Images to AWS ECR
# Usage: .\scripts\build-and-push.ps1 -Region us-east-1

param(
    [string]$Region = "us-east-1",
    [string]$AccountId = ""
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Docker Build & Push to AWS ECR" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Get Account ID if not provided
if ([string]::IsNullOrEmpty($AccountId)) {
    Write-Host "Fetching AWS Account ID..." -ForegroundColor Yellow
    try {
        $AccountId = (aws sts get-caller-identity --query Account --output text).Trim()
        if ([string]::IsNullOrEmpty($AccountId)) {
            Write-Host "ERROR: Could not get AWS Account ID. Make sure AWS CLI is configured." -ForegroundColor Red
            exit 1
        }
    } catch {
        Write-Host "ERROR: AWS CLI not configured. Run 'aws configure' first." -ForegroundColor Red
        exit 1
    }
}

Write-Host "Configuration:" -ForegroundColor Green
Write-Host "  Account ID: $AccountId" -ForegroundColor White
Write-Host "  Region: $Region" -ForegroundColor White
Write-Host ""

$BackendRepo = "$AccountId.dkr.ecr.$Region.amazonaws.com/multiagent-backend:latest"
$FrontendRepo = "$AccountId.dkr.ecr.$Region.amazonaws.com/multiagent-frontend:latest"

# Step 1: ECR Login
Write-Host "Step 1: Logging into ECR..." -ForegroundColor Yellow
try {
    aws ecr get-login-password --region $Region | docker login --username AWS --password-stdin "$AccountId.dkr.ecr.$Region.amazonaws.com"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to login to ECR. Check your AWS credentials." -ForegroundColor Red
        exit 1
    }
    Write-Host "✓ Logged into ECR successfully" -ForegroundColor Green
} catch {
    Write-Host "ERROR: ECR login failed: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 2: Create ECR repositories if they don't exist
Write-Host "Step 2: Checking ECR repositories..." -ForegroundColor Yellow
try {
    aws ecr describe-repositories --repository-names multiagent-backend --region $Region 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Creating multiagent-backend repository..." -ForegroundColor Yellow
        aws ecr create-repository --repository-name multiagent-backend --region $Region
    } else {
        Write-Host "✓ multiagent-backend repository exists" -ForegroundColor Green
    }
} catch {
    Write-Host "Creating multiagent-backend repository..." -ForegroundColor Yellow
    aws ecr create-repository --repository-name multiagent-backend --region $Region | Out-Null
}

try {
    aws ecr describe-repositories --repository-names multiagent-frontend --region $Region 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Creating multiagent-frontend repository..." -ForegroundColor Yellow
        aws ecr create-repository --repository-name multiagent-frontend --region $Region
    } else {
        Write-Host "✓ multiagent-frontend repository exists" -ForegroundColor Green
    }
} catch {
    Write-Host "Creating multiagent-frontend repository..." -ForegroundColor Yellow
    aws ecr create-repository --repository-name multiagent-frontend --region $Region | Out-Null
}

Write-Host ""

# Step 3: Build Backend
Write-Host "Step 3: Building backend image..." -ForegroundColor Yellow
try {
    docker build -f backend/Dockerfile -t multiagent-backend:latest .
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Backend build failed" -ForegroundColor Red
        exit 1
    }
    Write-Host "✓ Backend image built successfully" -ForegroundColor Green
    
    docker tag multiagent-backend:latest $BackendRepo
    Write-Host "✓ Backend image tagged" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Backend build error: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 4: Build Frontend
Write-Host "Step 4: Building frontend image..." -ForegroundColor Yellow
try {
    docker build -f frontend/Dockerfile --build-arg VITE_API_BASE=/api -t multiagent-frontend:latest .
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Frontend build failed" -ForegroundColor Red
        exit 1
    }
    Write-Host "✓ Frontend image built successfully" -ForegroundColor Green
    
    docker tag multiagent-frontend:latest $FrontendRepo
    Write-Host "✓ Frontend image tagged" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Frontend build error: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 5: Push Backend
Write-Host "Step 5: Pushing backend image to ECR..." -ForegroundColor Yellow
try {
    docker push $BackendRepo
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Backend push failed" -ForegroundColor Red
        exit 1
    }
    Write-Host "✓ Backend image pushed successfully" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Backend push error: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 6: Push Frontend
Write-Host "Step 6: Pushing frontend image to ECR..." -ForegroundColor Yellow
try {
    docker push $FrontendRepo
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Frontend push failed" -ForegroundColor Red
        exit 1
    }
    Write-Host "✓ Frontend image pushed successfully" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Frontend push error: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  ✓ All images pushed successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Backend Image URI:" -ForegroundColor Yellow
Write-Host "  $BackendRepo" -ForegroundColor White
Write-Host ""
Write-Host "Frontend Image URI:" -ForegroundColor Yellow
Write-Host "  $FrontendRepo" -ForegroundColor White
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Create ECS task definitions using these image URIs" -ForegroundColor White
Write-Host "  2. Deploy to ECS cluster" -ForegroundColor White
Write-Host "  3. Configure load balancer and networking" -ForegroundColor White
Write-Host ""

