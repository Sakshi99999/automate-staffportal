
"""
EXPOPASS STAFF PORTAL
Daily Automated Testing and Email Report
"""

import json
import os
import subprocess
import sys

from pathlib import Path
from datetime import datetime


# ==========================================
# CONFIGURATION
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from utils.ai_summary import read_results


TASK = "EXPOPASS Staff Portal Daily QA"

DEV_URL = "https://staffportal-dev.eventpass.biz"

EXPECTED_CHECKPOINTS = 51

RUNS = ROOT / "reports" / "runs"

STATE = ROOT / "reports" / "schedule_complete.json"


# ==========================================
# CHECK COMPLETION
# ==========================================

def complete(data, report, code):

    summary = report["summary"]

    checkpoints = report["checkpoint_results"]

    counts = data["counts"]

    checkpoint_ids = {
        item["test_id"]
        for item in checkpoints
    }

    return (
        code == 0

        and data["total"] == EXPECTED_CHECKPOINTS

        and len(checkpoints) == EXPECTED_CHECKPOINTS

        and len(checkpoint_ids) == EXPECTED_CHECKPOINTS

        and counts.get("PASS", 0) == EXPECTED_CHECKPOINTS

        and counts.get("FAIL", 0) == 0

        and counts.get("SKIP", 0) == 0

        and counts.get("NOT EXECUTED", 0) == 0

        and all(
            item["status"] == "PASS"
            for item in checkpoints
        )

        and summary["total"] > 0

        and summary["passed"] == summary["total"]

        and summary["failed"] == 0

        and summary["skipped"] == 0

        and summary["not_executed"] == 0
    )


# ==========================================
# DISABLE TASK SCHEDULER
# ==========================================

def disable():

    subprocess.run(
        [
            "schtasks.exe",
            "/Change",
            "/TN",
            TASK,
            "/DISABLE"
        ],
        check=True
    )

    print(
        "[SCHEDULE] Task disabled successfully",
        flush=True
    )


# ==========================================
# MAIN PROCESS
# ==========================================

def main():

    os.chdir(ROOT)

    print("=" * 60)

    print("EXPOPASS DAILY AUTOMATION")

    print(
        "Started:",
        datetime.now().strftime(
            "%d/%m/%Y %H:%M:%S"
        )
    )

    print("=" * 60)

    # Prevent execution after verified completion.

    if STATE.exists():

        print(
            "[SCHEDULE] Completion record exists",
            flush=True
        )

        disable()

        return 0

    RUNS.mkdir(
        parents=True,
        exist_ok=True
    )

    # ======================================
    # ENVIRONMENT
    # ======================================

    env = os.environ.copy()

    env.update({

        "BASE_URL": DEV_URL,

        "QA_VISUAL": "0",

        "QA_EMAIL_ENABLED": "1",

        "PYTHONIOENCODING": "utf-8",

        "PYTHONUTF8": "1",

        "PYTEST_ADDOPTS": ""
    })

    env.pop(
        "QA_SCHEDULE_COMPLETE",
        None
    )

    # SAFE_MODE is inherited from the
    # existing environment configuration.

    before = {
        path
        for path in RUNS.glob("*")
        if path.is_dir()
    }

    # ======================================
    # RUN ALL TESTS
    # ======================================

    print(
        "[SCHEDULE] Running all test modules",
        flush=True
    )

    code = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests",
            "--browser",
            "chromium",
            "--capture=tee-sys",
            "--tb=short",
            "-rs"
        ],
        env=env,
        cwd=ROOT
    ).returncode

    print(
        f"[PYTEST] Exit code: {code}",
        flush=True
    )

    # Exit code 0 = All tests passed.
    # Exit code 1 = Some tests failed.
    # Other codes = Pytest execution error.

    if code not in (0, 1):

        raise RuntimeError(
            f"Pytest execution error: {code}"
        )

    # ======================================
    # FIND CURRENT REPORT
    # ======================================

    fresh = [
        path
        for path in set(RUNS.glob("*")) - before
        if path.is_dir()
    ]

    if len(fresh) != 1:

        raise RuntimeError(
            "Expected exactly one fresh report. "
            "No stale report will be emailed."
        )

    run = fresh[0]

    excel = run / "automation_report.xlsx"

    json_file = run / "test_results.json"

    html_file = run / "automation_report.html"

    for file in (
        excel,
        json_file,
        html_file
    ):

        if not file.is_file():

            raise RuntimeError(
                f"Report missing: {file.name}"
            )

    data = read_results(excel)

    report = json.loads(
        json_file.read_text(
            encoding="utf-8"
        )
    )

    if report["environment"] != "DEV":

        raise RuntimeError(
            "Unexpected test environment"
        )

    if report["run_id"] != run.name:

        raise RuntimeError(
            "Report Run ID mismatch"
        )

    # ======================================
    # CHECK TEST RESULTS
    # ======================================

    done = complete(
        data,
        report,
        code
    )

    print("=" * 60)

    print("DAILY CHECKPOINT SUMMARY")

    print(
        "RUN ID:",
        run.name
    )

    print(
        "PASS:",
        data["counts"].get("PASS", 0)
    )

    print(
        "FAIL:",
        data["counts"].get("FAIL", 0)
    )

    print(
        "SKIP:",
        data["counts"].get("SKIP", 0)
    )

    print(
        "NOT EXECUTED:",
        data["counts"].get("NOT EXECUTED", 0)
    )

    print(
        "TOTAL:",
        data["total"]
    )

    print(
        "COMPLETE:",
        done
    )

    print("=" * 60)

    env["QA_SCHEDULE_RUN_ID"] = run.name

    if done:

        env["QA_SCHEDULE_COMPLETE"] = "1"

    # ======================================
    # SEND EXISTING EMAIL REPORT
    # ======================================

    print(
        "[EMAIL] Sending daily report",
        flush=True
    )

    subprocess.run(
        [
            sys.executable,
            "tools/daily_report.py",
            "--excel",
            str(excel),
            "--send"
        ],
        env=env,
        cwd=ROOT,
        check=True
    )

    sent = (
        ROOT
        / "reports"
        / "daily_summary"
        / run.name
        / "sent.json"
    )

    if not sent.is_file():

        raise RuntimeError(
            "SMTP acceptance record not found. "
            "Schedule remains active."
        )

    print(
        "[EMAIL] SMTP acceptance recorded",
        flush=True
    )

    # ======================================
    # AUTO STOP
    # ======================================

    if done:

        STATE.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        tmp = STATE.with_suffix(".tmp")

        tmp.write_text(
            json.dumps(
                {
                    "run_id": run.name,

                    "completed_at":
                        datetime.now().isoformat(),

                    "total":
                        EXPECTED_CHECKPOINTS,

                    "passed":
                        EXPECTED_CHECKPOINTS,

                    "failed": 0,

                    "email_sent": True
                },
                ensure_ascii=False,
                indent=4
            ),
            encoding="utf-8"
        )

        tmp.replace(STATE)

        print(
            "[COMPLETE] All 51 checkpoints passed",
            flush=True
        )

        disable()

    else:

        print(
            "[RESULT] Not all 51 checkpoints passed",
            flush=True
        )

        print(
            "[SCHEDULE] Testing will continue "
            "at the next scheduled time",
            flush=True
        )

    # ======================================
    # WORKFLOW STATUS
    # ======================================

    print("=" * 60)

    print(
        "[SCHEDULE] Workflow completed successfully",
        flush=True
    )

    print(
        "[SCHEDULE] Execution status: SUCCESS",
        flush=True
    )

    print(
        "[RESULT] All checkpoints passed:",
        done,
        flush=True
    )

    print("=" * 60)

    # Workflow completed successfully.
    # Test failures remain recorded in the report.
    # Scheduler stays active until all 51 pass.

    return 0


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        sys.exit(main())

    except Exception as error:

        print(
            f"[SCHEDULE ERROR] "
            f"{type(error).__name__}: {error}",
            flush=True
        )

        sys.exit(1)
