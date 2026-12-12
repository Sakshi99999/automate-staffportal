$env:SAFE_MODE = "0"
$env:QA_VISUAL = "1"

try {

    .\.venv\Scripts\python.exe -m pytest tests/test_staff_e2e.py --browser chromium --headed --slowmo 500 --capture=tee-sys --tb=short -rs

    $latest = Get-ChildItem ".\reports\runs" -Directory |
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
    }

}
finally {

    Remove-Item Env:SAFE_MODE -ErrorAction SilentlyContinue
    Remove-Item Env:QA_VISUAL -ErrorAction SilentlyContinue

}