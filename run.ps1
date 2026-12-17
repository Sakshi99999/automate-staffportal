$env:SAFE_MODE = "0"
$env:QA_VISUAL = "1"

Set-Location $PSScriptRoot
$before = @(Get-ChildItem ".\reports\runs" -Directory -ErrorAction SilentlyContinue | ForEach-Object Name)
try {

    .\.venv\Scripts\python.exe -m pytest tests/test_staff_e2e.py --browser chromium --headed --slowmo 150 --capture=tee-sys --tb=short -rs

    $testExit = $LASTEXITCODE
    $latest = Get-ChildItem ".\reports\runs" -Directory |
        Where-Object { $_.Name -notin $before } |
        Sort-Object Name -Descending |
        Select-Object -First 1

    if ($latest) {

        $report = Join-Path $latest.FullName "automation_report.html"

        if (Test-Path $report) {

            Write-Host ""
            Write-Host "Opening Automation Report..." -ForegroundColor Green
            Write-Host $report

            Invoke-Item $report

        } else {

            Write-Host "HTML Report not found." -ForegroundColor Red

        }
        $excel = Join-Path $latest.FullName "automation_report.xlsx"
        if (Test-Path $excel) {
            & .\.venv\Scripts\python.exe tools/daily_report.py --excel $excel --send
            if ($LASTEXITCODE -ne 0) { Write-Warning "Summary generation failed" }
        }

    }

}
finally {

    Remove-Item Env:SAFE_MODE -ErrorAction SilentlyContinue
    Remove-Item Env:QA_VISUAL -ErrorAction SilentlyContinue

}
exit $testExit
