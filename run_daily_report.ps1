Set-Location $PSScriptRoot
& .\.venv\Scripts\python.exe tools/daily_report.py --send
exit $LASTEXITCODE
