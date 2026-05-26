param(
    [Parameter(Mandatory = $true)]
    [string]$WorkbookPath,
    [string]$Sheet = "Summary",
    [string]$PythonCommand = ""
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

if ([string]::IsNullOrWhiteSpace($PythonCommand)) {
    $VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
    if (Test-Path $VenvPython) {
        $PythonCommand = $VenvPython
    } else {
        $PythonCommand = "python"
    }
}

& $PythonCommand -m src.main --excel $WorkbookPath --sheet $Sheet --daily
