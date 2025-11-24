# How to Run the Multi-Agent Project in Browser

## Current Status
✅ **Backend is running** on http://localhost:8000
✅ **Frontend is running** on http://localhost:5173

- **Frontend UI**: http://localhost:5173 (Open this in your browser!)
- **Backend API**: http://localhost:8000/api
- **API docs**: http://localhost:8000/docs

## Issue Fixed!

The problem was that **Node.js was installed but not in your PATH**. The issue has been resolved:
- ✅ Added Node.js to PATH
- ✅ Installed frontend dependencies
- ✅ Started both servers

## Quick Start Scripts

I've created helper scripts for you to easily start the servers in the future:

### Start Backend:
```powershell
.\start-backend.ps1
```

### Start Frontend:
```powershell
.\start-frontend.ps1
```

**Note**: The frontend script automatically fixes the PATH issue and installs dependencies if needed.

## Manual Start (Alternative Method)

If you need to start them manually:

**Terminal 1 - Backend:**
```powershell
cd C:\Users\DELL\Desktop\MultiAgent
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Frontend:**
```powershell
cd C:\Users\DELL\Desktop\MultiAgent\frontend
$env:Path += ";C:\Program Files\nodejs"  # Fix PATH issue
npm install --legacy-peer-deps  # If dependencies not installed
npm run dev
```

## Permanent Fix for PATH Issue

To permanently fix the Node.js PATH issue so you don't need to set it each time:

1. Open **System Properties** → **Environment Variables**
2. Under **System Variables**, find **Path** and click **Edit**
3. Click **New** and add: `C:\Program Files\nodejs`
4. Click **OK** on all windows
5. Restart your terminal

## Troubleshooting

If the frontend can't connect to the backend:
- Make sure the backend is running on port 8000
- Check that the Vite proxy is configured correctly in `frontend/vite.config.ts`

If you get "npm is not recognized":
- Add Node.js to PATH (see above) or use the helper scripts
- The frontend script (`start-frontend.ps1`) automatically fixes this

