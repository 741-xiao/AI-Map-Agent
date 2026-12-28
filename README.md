# AI-Map-Agent

AI-powered map navigation workspace with Android, Web, FastAPI, AMap Web Service, official AMap MCP, and configurable LLM providers.

## Quick start

### Backend

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH = (Get-Location).Parent.Path
.\.venv\Scripts\uvicorn.exe backend.api.main:app --reload --port 8000
```

Copy `.env.example` to `.env` and set `AMAP_WEB_KEY` before real AMap queries.

### Web

```powershell
cd apps/web
npm install
npm run dev
```

### Android

```powershell
cd apps/android
.\gradlew.bat assembleDebug
```

The default debug APK is under `C:/AIMapAgentBuild/app/outputs/apk/debug/app-debug.apk`.
Pass `-PaiMapBuildDir=<ASCII path>` to use another build root.
The default Android backend URL is `http://10.0.2.2:8000`, which is emulator-only.
For a physical device, set `AI_MAP_API_BASE_URL` to a reachable LAN or deployed HTTPS URL before building.
Android Key injection is optional. Users can open the in-app Settings screen and enter their own Android Key. The build script accepts `-ApiBaseUrl <url>` without `-AmapKeyFile` for this workflow.
The same Settings screen can send the user's AMap Web/MCP and LLM provider settings to the selected backend through `POST /api/v1/config`.

## First business loop

The first supported command is nearby restaurant search within 3 km, ranked by returned distance, rating, and price fields, followed by a real route query. Unknown provider fields remain unknown. See `docs/PROGRESS.md` and `docs/AMAP_SETUP.md` for current blockers.
