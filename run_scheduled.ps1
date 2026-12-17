$ErrorActionPreference = 'Stop'

Set-Location $PSScriptRoot

$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

if (!(Test-Path $python)) {
    throw 'Python virtual environment not found.'
}

$logs = Join-Path $PSScriptRoot 'reports\scheduler_logs'

New-Item -ItemType Directory -Force $logs | Out-Null

$log = Join-Path $logs (
    (Get-Date -Format 'yyyyMMdd_HHmmss_fff') + '.log'
)

"========================================" | Tee-Object -FilePath $log
"EXPOPASS DAILY AUTOMATION" | Tee-Object -FilePath $log -Append
"Started: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" | Tee-Object -FilePath $log -Append
"========================================" | Tee-Object -FilePath $log -Append

& $python -u tools/scheduled_run.py 2>&1 |
    Tee-Object -FilePath $log -Append

$exitCode = $LASTEXITCODE

"Finished: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" |
    Tee-Object -FilePath $log -Append

"Exit Code: $exitCode" |
    Tee-Object -FilePath $log -Append

exit $exitCode