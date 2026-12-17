import argparse, json, os, sys
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from utils.ai_summary import read_results, analyze
from utils.summary_dashboard import render
from utils.email_sender import send_report

def main():
    load_dotenv(ROOT/'.env')
    parser = argparse.ArgumentParser()
    parser.add_argument('--excel', type=Path)
    parser.add_argument('--send', action='store_true')
    args = parser.parse_args()
    if args.excel:
        excel = args.excel.resolve()
    else:
        candidates = sorted((ROOT/'reports/runs').glob('*/automation_report.xlsx'))
        if not candidates:
            print('No test report available'); return
        excel = candidates[-1]
    run_id = excel.parent.name
    if args.send:
        if excel.parent.parent.resolve() != (ROOT/'reports/runs').resolve():
            raise ValueError('Only actual run reports can be sent')
        if datetime.fromtimestamp(excel.stat().st_mtime).date() != datetime.now().date():
            print('No new report today; nothing sent'); return
    data = read_results(excel)
    out = ROOT/'reports/daily_summary'/run_id
    out.mkdir(parents=True,exist_ok=True)
    sent = out/'sent.json'; lock = out/'sending.lock'
    if args.send and (sent.exists() or lock.exists()):
        print('Already sent or pending manual verification'); return
    mode, analysis = analyze(data)
    html = render(data,mode,analysis,run_id)
    (out/'daily_summary.html').write_text(html,encoding='utf-8')
    (out/'summary.json').write_text(json.dumps({'run_id':run_id,**data,'analysis_mode':mode,'analysis':analysis},ensure_ascii=False,indent=2),encoding='utf-8')
    print(out/'daily_summary.html')
    if args.send:
        if os.getenv('QA_EMAIL_ENABLED') != '1':
            print('Email disabled; preview only'); return
        with lock.open('x') as f: f.write(datetime.now().isoformat())
        # Keep lock on failure: SMTP delivery may be ambiguous.
        try:
            send_report(html,run_id,excel,data)
        except Exception as exc:
            print(f"Email failed: {type(exc).__name__}. Check SMTP settings and delivery before retrying.", file=sys.stderr)
            raise
        sent.write_text(json.dumps({'sent_at':datetime.now().isoformat()}),encoding='utf-8')
        lock.unlink()
        print('Email accepted by SMTP server')

if __name__ == '__main__': main()
