"""Run the requested matched service matrix through the existing network runner."""
import json
from pathlib import Path
import subprocess

BASE = Path(__file__).resolve().parent
config = json.loads((BASE/'stock-config.json').read_text())
rows = []
for arm in config['arms']:
    result = subprocess.run(arm['command'], check=False)
    rows.append(dict(arm=arm['name'], run=arm['run'], returncode=result.returncode))
    (BASE/'stock-run-status.json').write_text(json.dumps(rows, indent=2)+'\n')
    print(json.dumps(rows[-1]), flush=True)
raise SystemExit(1 if any(row['returncode'] for row in rows) else 0)
