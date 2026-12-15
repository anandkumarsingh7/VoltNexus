# VoltNexus

EV Battery Lifecycle Intelligence & Circular Energy Platform.

This repository is at **Phase 0**: the project skeleton only. Battery analytics, authentication, and the dashboard are not built yet.

## Folders

| Folder | Purpose |
| --- | --- |
| `frontend/` | React + Vite + Tailwind CSS |
| `backend/` | Python virtual environment and FastAPI |
| `datasets/` | Empty. Dataset files belong here in a later phase. |
| `docs/` | Empty. Project notes can go here later. |

## Database

PostgreSQL database name: `voltnexus_db`.

Credentials are read from environment variables. Copy the example file and edit the copy:

```powershell
cd backend
copy .env.example .env
```

Then set `DB_USER` and `DB_PASSWORD` in `backend/.env`. Do not commit that file, and do not put the password in source code.

The API health check does not connect to PostgreSQL. It only reports whether those two variables are set.

## Run the frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite prints a local address, usually `http://127.0.0.1:5173`.

## Run the backend

From the `backend` folder, using the virtual environment directly (this does not require activating the environment):

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health check: `http://127.0.0.1:8000/health`

Optional activation, if your PowerShell execution policy allows scripts:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Recreate the backend environment

Only needed on a new machine. Python 3.14 is the interpreter used here.

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
