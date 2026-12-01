import json
from pathlib import Path

P = Path('/workspace/research/investment-desk-web/data/candidates.json')
d = json.loads(P.read_text(encoding='utf-8'))
t = d['blocks'][64]
assert t['t'] == 'table' and t['cols'][0] == '판정', t['cols']

rows = t['rows']
rows[0][5] = "**EV/ARR 11.4x** · FCF 마진 21% · P/FCF 62x"
rows[0][7] = "net new ARR <$100M · FY28 <18%"
rows[1][5] = "**EV/ARR 7.0x** · non-GAAP OP 10% · GAAP GM 72%"
rows[1][7] = "ARR <15% · GAAP GM <70%"
rows[2][5] = "**EV/S 22.4x**(FY27) · NGS ARR 33x · P/E 93x"
rows[2][7] = "NGS ARR <30% · 가이드 하향"
rows[3][5] = "**EV/S 38.7x** · ARR 37.6x · P/E 182x"
rows[3][7] = "net new ARR <$300M · ARR <20%"
rows[4][5] = "**EV/S 39.7x** · P/E 246x · FCF 13%"
rows[4][7] = "매출 <30% · FCF <8%"
rows[5][5] = "**1.135 CRWD주 = $264.42** · 스프레드 **2.5%**"
rows[5][7] = "주주 부결 · 규제 차단"

P.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(rows, ensure_ascii=False, indent=1)[:600])
