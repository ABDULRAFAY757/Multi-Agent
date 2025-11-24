# ECR Login Script
# Usage: .\scripts\ecr-login.ps1 -Region us-east-1

param(
    [string]$Region = "us-east-1"
)

Write-Host "Logging into AWS ECR..." -ForegroundColor Yellow

try {
    $AccountId = (aws sts get-caller-identity --query Account --output text).Trim()
    
    if ([string]::IsNullOrEmpty($AccountId)) {
        Write-Host "ERROR: Could not get AWS Account ID. Run 'aws configure' first." -ForegroundColor Red
        exit 1
    }
    
    $ECRRegistry = "$AccountId.dkr.ecr.$Region.amazonaws.com"
    
    Write-Host "Account ID: $AccountId" -ForegroundColor Green
    Write-Host "Region: $Region" -ForegroundColor Green
    Write-Host "Registry: $ECRRegistry" -ForegroundColor Green
    Write-Host ""
    
    aws ecr get-login-password --region $Region | docker login --username AWS --password-stdin $ECRRegistry
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Successfully logged into ECR!" -ForegroundColor Green
    } else {
        Write-Host "ERROR: Failed to login to ECR" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Make sure AWS CLI is installed and configured." -ForegroundColor Yellow
    exit 1
}

