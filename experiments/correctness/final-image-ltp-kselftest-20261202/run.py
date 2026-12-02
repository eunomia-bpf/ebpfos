"""Host dry runs and one Native/AOT pair of the retained correctness lists."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from collections import Counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(ROOT))
from tools.eval.correctness import ltp, kselftest

config = json.loads((HERE/'config.json').read_text())

def command(suite):
    p = config['suites'][suite]
    return [sys.executable,p['runner'],'--tree',config['tree'],'--out',p['raw'],
            '--cases',str(Path(config['input_root'])/suite),'--timeout',str(p['timeout_seconds']),
            '--arms','native,aot']

def dry_run(suite):
    names = (HERE/(suite+'-items.txt')).read_text().splitlines()
    directory = Path(config['input_root'])/suite/('ltp' if suite=='ltp' else 'kst')
    actual = sorted(p.name for p in directory.iterdir() if p.is_file())
    if sorted(names) != actual:
        raise SystemExit(suite+': selected item list differs')
    done = subprocess.run(command(suite)+['--dry-run'],cwd=ROOT,capture_output=True,text=True,check=True)
    module = ltp if suite=='ltp' else kselftest
    script = module.launch(actual,config['suites'][suite]['timeout_seconds'])
    subprocess.run(['bash','-n'],input=script,text=True,check=True)
    record = dict(suite=suite,items=len(names),runner=json.loads(done.stdout),shell_syntax_rc=0,build=False,guest=False)
    (Path(config['input_root'])/(suite+'-dry-run.json')).write_text(json.dumps(record,indent=2)+'\n')
    print(suite,len(names),'host dry-run rc 0',flush=True)

def summarize(suite):
    raw = Path(config['suites'][suite]['raw'])
    dest = HERE/suite
    dest.mkdir(exist_ok=True)
    fields = ['case' if suite=='ltp' else 'test','native_rc','aot_rc','native_lines','aot_lines','compared','same']
    rows = list(csv.DictReader((raw/'results.csv').open()))
    for row in rows:
        for arm in ('native','aot'):
            rc = row[arm+'_rc']
            row[arm+'_status'] = ('missing' if rc=='absent' else 'pass' if rc=='0' else
                                  'skip' if rc==('32' if suite=='ltp' else '4') else 'fail')
    fields += ['native_status','aot_status']
    with (dest/'results.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    for name in ('differences.csv','unpaired.csv','images.json','incomplete.json'):
        source=raw/name
        if source.exists(): (dest/name).write_bytes(source.read_bytes())
    record=dict(suite=suite,items=len(rows),compared=sum(r['compared']=='True' for r in rows),
                same=sum(r['same']=='True' for r in rows),
                different=sum(r['compared']=='True' and r['same']!='True' for r in rows),
                unpaired=sum(r['compared']!='True' for r in rows),raw=str(raw))
    for arm in ('native','aot'):
        record[arm]=dict(status_counts=dict(Counter(r[arm+'_status'] for r in rows)),
                         exit_counts=dict(Counter(r[arm+'_rc'] for r in rows)))
    (dest/'summary.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record),flush=True)

mode=sys.argv[1]
if mode=='dry-run':
    for suite in config['suites']: dry_run(suite)
elif mode in config['suites']:
    raw=Path(config['suites'][mode]['raw']);raw.mkdir(parents=True,exist_ok=True)
    execution=dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),command=command(mode))
    (raw/'execution.json').write_text(json.dumps(execution,indent=2)+'\n')
    with (raw/'runner.log').open('w') as log:
        done=subprocess.run(command(mode),cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    execution['runner_returncode']=done.returncode
    (raw/'execution.json').write_text(json.dumps(execution,indent=2)+'\n')
    summarize(mode)
    (HERE/mode/'execution.json').write_text(json.dumps(execution,indent=2)+'\n')
    raise SystemExit(done.returncode)
else:
    raise SystemExit('mode: dry-run, ltp, kselftest')
