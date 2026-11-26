Set-Location -Path $PSScriptRoot
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "Starting Employee Management System (EMS)..." -ForegroundColor Green
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Opening in browser: http://127.0.0.1:8000/" -ForegroundColor Yellow
Start-Process "http://127.0.0.1:8000/"
python manage.py runserver 127.0.0.1:8000
