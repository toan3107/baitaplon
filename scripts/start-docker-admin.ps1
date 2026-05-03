Write-Host "Starting services required by Docker Desktop..." -ForegroundColor Cyan

Start-Service WSLService -ErrorAction SilentlyContinue
Start-Service vmcompute
Start-Service com.docker.service

Start-Process -FilePath "C:\Program Files\Docker\Docker\Docker Desktop.exe"

Write-Host "Docker Desktop was requested to start. Wait until it finishes starting, then run:" -ForegroundColor Green
Write-Host "  cd E:\a\face-access-control"
Write-Host "  docker-compose up -d --build"

