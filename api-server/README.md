# API server

## Setup

```powershell
Set-Location .\api-server
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Run

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

起動後は http://127.0.0.1:8000/docs を開いてください。
