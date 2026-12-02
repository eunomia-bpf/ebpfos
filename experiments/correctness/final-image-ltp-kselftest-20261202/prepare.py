"""Prepare original correctness item sets, then run host-only dry runs."""
import concurrent.futures
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.eval.correctness import ltp, kselftest

config = json.loads((HERE/'config.json').read_text())
inputs = Path(config['input_root'])
inputs.mkdir(parents=True, exist_ok=True)

def prepare(suite):
    names = (HERE/(suite+'-items.txt')).read_text().splitlines()
    if suite == 'ltp':
        source = Path(config['ltp_source'])
        binaries = ltp.build(source, ltp.libltp(source))
        found = {p.name:p for p in binaries}
        destination = inputs/suite/'ltp'
    else:
        kselftest.TARGETS = sorted({name.split('__', 1)[0] for name in names})
        binaries = kselftest.build()
        found = {kselftest.label(p):p for p in binaries}
        destination = inputs/suite/'kst'
    destination.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name in found:
            shutil.copy2(found[name], destination/name)
    missing = [name for name in names if name not in found]
    record = dict(suite=suite,requested=len(names),built=len(binaries),selected=len(names)-len(missing),missing=missing)
    (inputs/(suite+'-preparation.json')).write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record),flush=True)
    return not missing

suites = sys.argv[1:] or ['ltp', 'kselftest']
with concurrent.futures.ThreadPoolExecutor(max_workers=len(suites)) as pool:
    ready = list(pool.map(prepare, suites))
if not all(ready):
    raise SystemExit(1)
subprocess.run([sys.executable,str(HERE/'run.py'),'dry-run'],cwd=ROOT,check=True)
