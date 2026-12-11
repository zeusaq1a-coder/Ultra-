$ErrorActionPreference = "Stop"

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Python launcher 'py' was not found. Install Python 3.11+ first."
}

py -3 -c "import sys; assert sys.version_info >= (3, 11), 'Python 3.11+ is required'"
py -3 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -e ".[all,dev]"
& .\.venv\Scripts\python.exe -m playwright install chromium

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Created .env. Add your API keys and model IDs before using AI features."
}

Write-Host "AI Hub installed. Activate with: .\.venv\Scripts\Activate.ps1"
Write-Host "Start the local MCP server with: ai-hub"
