param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^https://github\.com/[^/]+/[^/]+\.git$')]
    [string]$RepoUrl
)

$ErrorActionPreference = "Stop"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw "Git is not installed. Install Git for Windows first."
}

if (-not (Test-Path .git)) {
    git init -b main
    if ($LASTEXITCODE -ne 0) { throw "git init failed" }
}

git add -A
if ($LASTEXITCODE -ne 0) { throw "git add failed" }

git diff --cached --quiet
if ($LASTEXITCODE -eq 1) {
    git commit -m "Build Personal AI Hub MCP server"
    if ($LASTEXITCODE -ne 0) { throw "git commit failed" }
} elseif ($LASTEXITCODE -ne 0) {
    throw "git diff --cached failed with exit code $LASTEXITCODE"
}

$ExistingRemote = git remote get-url origin 2>$null
if ($LASTEXITCODE -eq 0) {
    git remote set-url origin $RepoUrl
} else {
    git remote add origin $RepoUrl
}
if ($LASTEXITCODE -ne 0) { throw "Could not configure the origin remote" }

git push -u origin main
if ($LASTEXITCODE -ne 0) {
    throw "Push failed. Check that the private GitHub repository exists and your Git credentials have write access."
}

Write-Host "Published Personal AI Hub to $RepoUrl"
