param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^tunnel_[A-Za-z0-9_-]{8,}$')]
    [string]$TunnelId,
    [string]$Profile = "personal-ai-hub",
    [switch]$Initialize
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$TunnelExe = Get-Command tunnel-client -ErrorAction SilentlyContinue

if (-not (Test-Path $PythonExe)) {
    throw "AI Hub virtual environment not found. Run scripts\install_windows.ps1 first."
}
if (-not $TunnelExe) {
    throw "tunnel-client not found. Install the official OpenAI Secure MCP Tunnel client, then reopen PowerShell."
}

$SecureKey = Read-Host "Enter your OpenAI Platform tunnel runtime API key" -AsSecureString
$Bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureKey)
try {
    $env:CONTROL_PLANE_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Bstr)
    $McpCommand = "\"$PythonExe\" -m ai_hub.server"
    Push-Location $ProjectRoot
    try {
        if ($Initialize) {
            & tunnel-client init --sample sample_mcp_stdio_local --profile $Profile --tunnel-id $TunnelId --mcp-command $McpCommand
            if ($LASTEXITCODE -ne 0) { throw "tunnel-client init failed with exit code $LASTEXITCODE" }
        }
        & tunnel-client doctor --profile $Profile --explain
        if ($LASTEXITCODE -ne 0) { throw "tunnel-client doctor failed with exit code $LASTEXITCODE" }
        Write-Host "Starting the private MCP tunnel. Keep this window open while ChatGPT uses the tools."
        & tunnel-client run --profile $Profile
        if ($LASTEXITCODE -ne 0) { throw "tunnel-client exited with code $LASTEXITCODE" }
    }
    finally {
        Pop-Location
    }
}
finally {
    Remove-Item Env:CONTROL_PLANE_API_KEY -ErrorAction SilentlyContinue
    if ($Bstr -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Bstr)
    }
}
