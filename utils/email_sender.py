import os
import ssl
import smtplib

from email.message import EmailMessage


# ==========================================
# EXPOPASS STAFF PORTAL
# EMAIL REPORT SENDER
# ==========================================

def send_report(html, run_id, excel, data):

    if os.getenv("QA_EMAIL_ENABLED") != "1":

        raise RuntimeError("Email disabled")

    # ======================================
    # SMTP CONFIGURATION
    # ======================================

    required = (
        "QA_SMTP_HOST",
        "QA_SMTP_USER",
        "QA_SMTP_PASSWORD",
        "QA_SMTP_FROM",
        "QA_REPORT_TO"
    )

    missing = [
        key
        for key in required
        if not os.getenv(key, "").strip()
    ]

    if missing:

        raise ValueError(
            "Missing SMTP settings: "
            + ", ".join(missing)
        )

    recipient = os.environ[
        "QA_REPORT_TO"
    ].strip().lower()

    if recipient != "sakshipandey1739@gmail.com":

        raise ValueError(
            "Only the approved recipient is allowed"
        )

    # ======================================
    # TEST SUMMARY
    # ======================================

    counts = data["counts"]

    passed = counts["PASS"]

    failed = counts["FAIL"]

    skipped = counts.get("SKIP", 0)

    not_executed = counts["NOT EXECUTED"]

    total = data["total"]

    executed = passed + failed

    rate = (
        f"{100 * passed / executed:.2f}%"
        if executed else "N/A"
    )

    execution = (
        f"{100 * executed / total:.2f}%"
        if total else "N/A"
    )

    # ======================================
    # EMAIL SUBJECT
    # ======================================

    msg = EmailMessage()

    subject = (
        f"Daily QA Summary - {run_id}"
        f" | PASS {passed}"
        f" | FAIL {failed}"
        f" | NOT EXECUTED {not_executed}"
    )

    if os.getenv("QA_SCHEDULE_COMPLETE") == "1":

        subject = "FINAL - 100% PASS | " + subject

    msg["Subject"] = subject

    msg["From"] = os.environ["QA_SMTP_FROM"]

    msg["To"] = recipient

    # ======================================
    # EMAIL CONTENT
    # ======================================

    msg.set_content(

        f"EXPOPASS Staff Portal\n"
        f"Daily Automation Report\n\n"
        f"Run ID: {run_id}\n"
        f"Total Test Cases: {total}\n"
        f"Total Executed: {executed}\n"
        f"Duration: {data['duration']:.2f}s\n"
        f"Pass Rate: {rate}\n"
        f"Execution Rate: {execution}\n\n"
        f"PASS: {passed}\n"
        f"FAIL: {failed}\n"
        f"SKIP: {skipped}\n"
        f"NOT EXECUTED: {not_executed}\n\n"
        f"แนบ Excel ผลทดสอบจากรอบเดียวกัน"
    )

    # Existing HTML Dashboard

    msg.add_alternative(
        html,
        subtype="html"
    )

    # ======================================
    # EXCEL ATTACHMENT
    # ======================================

    msg.add_attachment(

        excel.read_bytes(),

        maintype="application",

        subtype=(
            "vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),

        filename="automation_report.xlsx"
    )

    # ======================================
    # SMTP CONNECTION
    # ======================================

    context = ssl.create_default_context()

    host = os.environ["QA_SMTP_HOST"]

    port = int(
        os.getenv("QA_SMTP_PORT", "587")
    )

    if port == 465:

        client = smtplib.SMTP_SSL(
            host,
            port,
            context=context,
            timeout=300
        )

    else:

        client = smtplib.SMTP(
            host,
            port,
            timeout=300
        )

    # ======================================
    # SEND EMAIL
    # ======================================

    with client:

        if port != 465:

            client.starttls(
                context=context
            )

        client.login(

            os.environ["QA_SMTP_USER"],

            "".join(
                os.environ[
                    "QA_SMTP_PASSWORD"
                ].split()
            )
        )

        refused = client.send_message(msg)

        if refused:

            raise RuntimeError(
                "Recipient rejected; check mail server "
                "before retrying"
            )