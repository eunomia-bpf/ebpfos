#!/usr/bin/env python3
"""Summarize every native static-call timing sample, including outliers."""
import json
from pathlib import Path
import re
import statistics
import sys

out = Path(sys.argv[1])
raw = (out/'summary.txt').read_text()
rows = [(int(r), int(m), int(t)/int(n)) for r, m, n, t in re.findall(
    r'repeat=(\d+) mode=(\d+) calls=(\d+) tsc_ticks=(\d+)', raw)]
def stats(values):
    values = list(values)
    return {'min': min(values), 'median': statistics.median(values), 'max': max(values)}
by = {m: [x for r, mm, x in rows if mm == m] for m in range(3)}
if any(len(values) != 50 for values in by.values()):
    raise SystemExit('expected 50 samples in each mode')
paired = {r: {m: x for rr, m, x in rows if rr == r} for r in range(50)}
result = {str(m): stats(values) for m, values in by.items()}
result['paired_delta'] = {str(m): statistics.median(v[m]-v[0] for v in paired.values())
                          for m in (1, 2)}
for name in ('patch', 'grace'):
    result[name+'_ms'] = stats(int(x)/1e6 for x in re.findall(name+r'_ns=(\d+)', raw))
text = json.dumps(result, indent=2)+'\n'
(out/'analysis.json').write_text(text)
print(text, end='')
