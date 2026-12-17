import os, ssl, smtplib
from email.message import EmailMessage

def send_report(html, run_id, excel, data):
    if os.getenv('QA_EMAIL_ENABLED') != '1':
        raise RuntimeError('Email disabled')
    required = ('QA_SMTP_HOST','QA_SMTP_USER','QA_SMTP_PASSWORD','QA_SMTP_FROM','QA_REPORT_TO')
    missing = [key for key in required if not os.getenv(key, '').strip()]
    if missing:
        raise ValueError('Missing SMTP settings: ' + ', '.join(missing))
    if os.environ['QA_REPORT_TO'].strip().lower() != 'sakshipandey1739@gmail.com':
        raise ValueError('Only the approved recipient is allowed')
    msg = EmailMessage()
    c = data['counts']
    msg['Subject'] = f"Daily QA Summary - {run_id} | PASS {c['PASS']} | FAIL {c['FAIL']} | NOT EXECUTED {c['NOT EXECUTED']}"
    msg['From'] = os.environ['QA_SMTP_FROM']
    msg['To'] = os.environ['QA_REPORT_TO']
    n = c['PASS'] + c['FAIL']
    rate = f"{100*c['PASS']/n:.2f}%" if n else 'N/A'
    execution = f"{100*n/data['total']:.2f}%" if data['total'] else 'N/A'
    msg.set_content(f"Run ID: {run_id}\nTotal Test Cases: {data['total']}\nTotal Executed: {n}\nDuration: {data['duration']:.2f}s\nPass Rate: {rate}\nExecution Rate: {execution}\nPASS: {c['PASS']}\nFAIL: {c['FAIL']}\nNOT EXECUTED: {c['NOT EXECUTED']}\nแนบ Excel ผลทดสอบจากรอบเดียวกัน")
    msg.add_alternative(html, subtype='html')
    msg.add_attachment(excel.read_bytes(), maintype='application', subtype='vnd.openxmlformats-officedocument.spreadsheetml.sheet', filename='automation_report.xlsx')
    context = ssl.create_default_context()
    host = os.environ['QA_SMTP_HOST']; port = int(os.getenv('QA_SMTP_PORT','587'))
    client = smtplib.SMTP_SSL(host, port, context=context, timeout=300) if port == 465 else smtplib.SMTP(host, port, timeout=300)
    with client:
        if port != 465:
            client.starttls(context=context)
        client.login(os.environ['QA_SMTP_USER'], ''.join(os.environ['QA_SMTP_PASSWORD'].split()))
        refused = client.send_message(msg)
        if refused:
            raise RuntimeError('Recipient rejected; check mail server before retrying')
