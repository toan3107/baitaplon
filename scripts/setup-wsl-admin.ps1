Write-Host "Enabling Windows features required by Docker Desktop..." -ForegroundColor Cyan

dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
if ($LASTEXITCODE -ne 0) {
  Write-Error "Failed to enable Microsoft-Windows-Subsystem-Linux. Run this script as Administrator."
  exit $LASTEXITCODE
}

dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart
if ($LASTEXITCODE -ne 0) {
  Write-Error "Failed to enable VirtualMachinePlatform. Run this script as Administrator."
  exit $LASTEXITCODE
}

Write-Host ""
Write-Host "WSL features were enabled. Restart Windows, then open Docker Desktop." -ForegroundColor Green
Write-Host "After Docker Desktop is running, start the project with:" -ForegroundColor Green
Write-Host "  cd E:\a\face-access-control"
Write-Host "  docker-compose up -d --build"

