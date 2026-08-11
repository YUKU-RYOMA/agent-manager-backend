$ErrorActionPreference = 'Stop'

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command py -ErrorAction SilentlyContinue }
if (-not $python) {
    $bundledPython = 'C:\Users\ryoma\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
    if (Test-Path $bundledPython) { $python = @{ Source = $bundledPython } }
}
if (-not $python) { throw 'Python 3.12 or newer was not found. Install Python and retry.' }

$pythonPath = $python.Source
if (-not (Test-Path '.venv\Scripts\python.exe')) { & $pythonPath -m venv .venv }
& .venv\Scripts\python.exe -m pip install --upgrade pip
& .venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Output 'Python environment is ready.'
Write-Output 'Run tests with: .venv\Scripts\python.exe -m pytest -q'
