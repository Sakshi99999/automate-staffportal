import argparse
import json
import os
import sys

from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv


# ==========================================
# EXPOPASS STAFF PORTAL
# DAILY SUMMARY AND EMAIL REPORT
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from utils.ai_summary import read_results, analyze
from utils.summary_dashboard import render
from utils.email_sender import send_report


def main():

    load_dotenv(ROOT / ".env")

    parser = argparse.ArgumentParser()

    parser.add_argument("--excel", type=Path)

    parser.add_argument("--send", action="store_true")

    args = parser.parse_args()

    # ======================================
    # SELECT REPORT
    # ======================================

    if args.excel:

        excel = args.excel.resolve()

    else:

        candidates = sorted(
            (ROOT / "reports" / "runs").glob(
                "*/automation_report.xlsx"
            )
        )

        if not candidates:

            print("No test report available")

            return

        excel = candidates[-1]

    if not excel.is_file():

        raise FileNotFoundError(
            "Excel report not found"
        )

    run_id = excel.parent.name

    # ======================================
    # VERIFY REPORT
    # ======================================

    if args.send:

        runs_dir = (
            ROOT / "reports" / "runs"
        ).resolve()

        if excel.parent.parent.resolve() != runs_dir:

            raise ValueError(
                "Only actual run reports can be sent"
            )

        scheduled_run_id = os.getenv(
            "QA_SCHEDULE_RUN_ID", ""
        )

        if scheduled_run_id != run_id:

            report_date = datetime.fromtimestamp(
                excel.stat().st_mtime
            ).date()

            if report_date != datetime.now().date():

                print(
                    "No new report today; nothing sent"
                )

                return

    # ======================================
    # READ RESULTS
    # ======================================

    data = read_results(excel)

    out = (
        ROOT
        / "reports"
        / "daily_summary"
        / run_id
    )

    out.mkdir(
        parents=True,
        exist_ok=True
    )

    sent = out / "sent.json"

    lock = out / "sending.lock"

    # ======================================
    # PREVENT DUPLICATE EMAIL
    # ======================================

    if args.send and (
        sent.exists() or lock.exists()
    ):

        print(
            "Already sent or pending manual verification"
        )

        return

    # ======================================
    # GENERATE EXISTING DASHBOARD
    # ======================================

    mode, analysis = analyze(data)

    html = render(
        data,
        mode,
        analysis,
        run_id
    )

    html_path = out / "daily_summary.html"

    html_path.write_text(
        html,
        encoding="utf-8"
    )

    (out / "summary.json").write_text(

        json.dumps(
            {
                "run_id": run_id,
                **data,
                "analysis_mode": mode,
                "analysis": analysis
            },
            ensure_ascii=False,
            indent=2
        ),

        encoding="utf-8"
    )

    print(
        f"[DASHBOARD] {html_path}",
        flush=True
    )

    # ======================================
    # SEND EMAIL REPORT
    # ======================================

    if args.send:

        if os.getenv("QA_EMAIL_ENABLED") != "1":

            print("Email disabled; preview only")

            return

        with lock.open("x") as file:

            file.write(
                datetime.now().isoformat()
            )

        try:

            send_report(
                html,
                run_id,
                excel,
                data
            )

        except Exception as exc:

            print(
                f"Email failed: {type(exc).__name__}. "
                "Check SMTP settings and delivery "
                "before retrying.",
                file=sys.stderr
            )

            raise

        sent.write_text(

            json.dumps(
                {
                    "run_id": run_id,
                    "sent_at": datetime.now().isoformat(),
                    "status": "SMTP_ACCEPTED"
                },
                ensure_ascii=False,
                indent=2
            ),

            encoding="utf-8"
        )

        lock.unlink()

        print(
            "[EMAIL] Email accepted by SMTP server",
            flush=True
        )


if __name__ == "__main__":

    main()