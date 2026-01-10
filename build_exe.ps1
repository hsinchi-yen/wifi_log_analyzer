$ErrorActionPreference = 'Stop'

# Builds a Windows .exe using PyInstaller.
# Output: dist\WiFiStressLogAnalyzer\WiFiStressLogAnalyzer.exe

Set-Location -Path (Split-Path -Parent $MyInvocation.MyCommand.Path)

if (-not (Test-Path -Path '.venv')) {
  python -m venv .venv
}

. .\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

pyinstaller --noconfirm --clean wifi_stress_log_analyzer.spec

$exePath = Join-Path (Get-Location) 'dist\WiFiStressLogAnalyzer\WiFiStressLogAnalyzer.exe'
if (Test-Path -Path $exePath) {
  Write-Host "Build complete: $exePath"
} else {
  Write-Host "Build finished, but exe not found at: $exePath"
}
