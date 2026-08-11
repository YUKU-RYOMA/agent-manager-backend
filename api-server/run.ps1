$python = 'C:\Users\ryoma\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path $python)) {
    Write-Error "Python runtime was not found: $python"
    exit 1
}

& $python -m pip install -r "$PSScriptRoot\requirements.txt"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Set-Location $PSScriptRoot
& $python -m uvicorn app.main:app --reload
