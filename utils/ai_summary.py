import json, math
from collections import Counter
from openpyxl import load_workbook
from testcases import TEST_CASES

STATUSES = ('PASS', 'FAIL', 'NOT EXECUTED')

def read_results(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = iter(wb['Checkpoint Report'].values)
        headers = next(rows)
        cases = {}
        details = {}
        for row in rows:
            item = dict(zip(headers, row))
            cid = item.get('Test Case ID')
            status = item.get('Status')
            if cid not in TEST_CASES or cid in cases or status not in STATUSES:
                raise ValueError('Invalid or duplicate checkpoint row')
            cases[cid] = status
            details[cid] = (item.get("Expected Result"), item.get("Actual Result"))
        if set(cases) != set(TEST_CASES):
            raise ValueError('Excel does not contain the complete catalog')
        # Verify the Excel statuses against the JSON from the same run.
        report = json.loads(path.with_name('test_results.json').read_text(encoding='utf-8'))
        if report['run_id'] != path.parent.name:
            raise ValueError('Run ID mismatch')
        checkpoints = report['checkpoint_results']
        json_cases = {r['test_id']: r['status'] for r in checkpoints}
        if len(checkpoints) != len(cases) or json_cases != cases:
            raise ValueError('Excel and JSON checkpoint statuses differ; email not sent')
        if any(details[r["test_id"]] != (r["expected"], r["actual"]) for r in checkpoints):
            raise ValueError("Excel and JSON result wording differs; email not sent")
        counts = Counter(cases.values())
        modules = {}
        for cid, status in cases.items():
            modules.setdefault(TEST_CASES[cid]['module'], Counter())[status] += 1
        duration = float(report['summary']['duration'])
        if not math.isfinite(duration) or duration < 0:
            raise ValueError('Invalid execution duration')
        return {'duration': duration, 'total': len(cases), 'counts': {s: counts[s] for s in STATUSES},
                'modules': {m: {s: c[s] for s in STATUSES} for m,c in modules.items()},
                'failed_ids': sorted(k for k,v in cases.items() if v == 'FAIL')}
    finally:
        wb.close()

def analyze(data):
    c = data['counts']
    return 'Verified result summary', (f"ผ่าน {c['PASS']} ไม่ผ่าน {c['FAIL']} ยังไม่ได้ทดสอบ {c['NOT EXECUTED']} กรณี "
        "ตรวจสอบหลักฐานของกรณีที่ไม่ผ่านก่อนสรุปว่าเป็นข้อบกพร่องของระบบ")
