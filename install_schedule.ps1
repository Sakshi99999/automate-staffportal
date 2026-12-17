param(
    [switch]$Reset,

    [ValidatePattern('^([01]\d|2[0-3]):[0-5]\d$')]
    [string]$Time = '09:00'
)

$ErrorActionPreference = 'Stop'

Set-Location $PSScriptRoot

$name = 'EXPOPASS Staff Portal Daily QA'

# ==========================================
# CHECK REQUIRED FILES
# ==========================================

if (!(Test-Path '.venv\Scripts\python.exe')) {
    throw 'Create .venv first.'
}

if (!(Test-Path '.env')) {
    throw 'Missing .env'
}

if (!(Test-Path '.\tools\scheduled_run.py')) {
    throw 'Missing scheduled_run.py'
}

if (!(Test-Path '.\run_scheduled.ps1')) {
    throw 'Missing run_scheduled.ps1'
}

$state = Join-Path $PSScriptRoot 'reports\schedule_complete.json'

if ((Test-Path $state) -and !$Reset) {
    throw 'Already completed. Use -Reset to start a new cycle.'
}

# ==========================================
# TASK ACTION
# ==========================================

$script = Join-Path $PSScriptRoot 'run_scheduled.ps1'

$action = New-ScheduledTaskAction `
    -Execute 'powershell.exe' `
    -Argument ('-NoProfile -ExecutionPolicy Bypass -File "' + $script + '"') `
    -WorkingDirectory $PSScriptRoot

# ==========================================
# DAILY SCHEDULE
# ==========================================

$trigger = New-ScheduledTaskTrigger `
    -Daily `
    -At $Time

$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

$principal = New-ScheduledTaskPrincipal `
    -UserId $user `
    -LogonType Interactive `
    -RunLevel Limited

# ==========================================
# TASK SETTINGS
# ==========================================

$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Hours 20) `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -WakeToRun

# ==========================================
# RESET COMPLETION STATE
# ==========================================

if ($Reset -and (Test-Path $state)) {
    Remove-Item $state
}

# ==========================================
# REGISTER TASK
# ==========================================

Register-ScheduledTask `
    -TaskName $name `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Force | Out-Null

Write-Host ''
Write-Host '========================================'
Write-Host 'EXPOPASS DAILY QA SCHEDULE'
Write-Host '========================================'
Write-Host "Task Name : $name"
Write-Host "Run Time  : $Time"
Write-Host 'Frequency : Every Day'
Write-Host 'Email     : After Test Completion'
Write-Host 'Auto Stop : All 51 Checkpoints PASS'
Write-Host '========================================'

Get-ScheduledTaskInfo -TaskName $name |
    Select-Object LastRunTime, NextRunTime, LastTaskResult