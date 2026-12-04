# Запуск демо Автоклуб8: http://127.0.0.1:8030
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

python -c "import fastapi, uvicorn" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Ставлю зависимости..."
    python -m pip install -r requirements.txt
}

Write-Host "Демо: http://127.0.0.1:8030"
Start-Process "http://127.0.0.1:8030"
python -m uvicorn app:app --host 127.0.0.1 --port 8030
