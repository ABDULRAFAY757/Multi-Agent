# PowerShell script to start the frontend development server
# This script fixes the PATH issue and starts the frontend

# Add Node.js to PATH if it exists
if (Test-Path "C:\Program Files\nodejs") {
    $env:Path += ";C:\Program Files\nodejs"
}

# Navigate to frontend directory
Set-Location "$PSScriptRoot\frontend"

# Check if node_modules exists
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    npm install --legacy-peer-deps
}

# Start the development server
Write-Host "Starting frontend development server..." -ForegroundColor Green
npm run dev






