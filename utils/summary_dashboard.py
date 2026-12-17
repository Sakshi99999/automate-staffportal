from html import escape


def render(data, mode, analysis, run_id):
    c = data['counts']
    total = data['total']
    n = c['PASS'] + c['FAIL']
    rate = f"{100*c['PASS']/n:.2f}%" if n else 'N/A'
    execution = f"{100*n/total:.2f}%" if total else 'N/A'
    colors = {'PASS': '#15803d', 'FAIL': '#b91c1c', 'NOT EXECUTED': '#64748b'}
    metrics = [('Total Test Cases', total), ('Total Executed', n),
               ('PASS', c['PASS']), ('FAIL', c['FAIL']),
               ('NOT EXECUTED', c['NOT EXECUTED']), ('Duration', f"{data['duration']:.2f}s"),
               ('Pass Rate', rate), ('Execution Rate', execution)]
    cells = [f'<td width="33%" style="padding:12px;background:#eef2f7;border:4px solid white;vertical-align:top"><b>{escape(k)}</b><br><strong style="font-size:24px;color:{colors.get(k,"#142b49")}">{escape(str(v))}</strong></td>' for k,v in metrics]
    cards = '<table role="presentation" width="100%" cellspacing="0">' + ''.join('<tr>'+''.join(cells[i:i+3])+'</tr>' for i in range(0,len(cells),3))+'</table>'
    statuses = ('PASS','FAIL','NOT EXECUTED')
    rows = ''
    for m,v in data['modules'].items():
        rows += '<tr><td style="padding:10px;border:1px solid #cbd5e1">'+escape(m)+'</td>'
        rows += ''.join(f'<td align="center" style="padding:10px;border:1px solid #cbd5e1;color:{colors[s]}">{v[s]}</td>' for s in statuses)+'</tr>'
    failed = escape(', '.join(data['failed_ids']) or 'ไม่มี')
    return f'''<!doctype html><html lang="th"><head><meta charset="utf-8"><title>Daily QA Summary</title></head><body style="font-family:Tahoma,Arial,sans-serif;color:#142b49;margin:24px"><div style="max-width:960px;margin:auto"><h1>EXPOPASS Staff Portal — QA Summary</h1><p>Run ID: {escape(run_id)}</p>{cards}<h2>Module Summary</h2><table width="100%" cellspacing="0" cellpadding="10" style="border-collapse:collapse"><tr style="background:#142b49;color:white"><th>Module</th><th>PASS</th><th>FAIL</th><th>NOT EXECUTED</th></tr>{rows}</table><h2>Failed checkpoints</h2><p style="color:#b91c1c">{failed}</p><h2>สรุปผลการทดสอบ</h2><p>{escape(analysis)}</p><p style="font-size:12px">Pass Rate = PASS / Total Executed × 100<br>Execution Rate = Total Executed / Total Test Cases × 100<br>Duration คือระยะเวลาที่บันทึกในรายงาน Pytest ไม่รวมการส่งอีเมล</p></div></body></html>'''
