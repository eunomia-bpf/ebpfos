#!/usr/bin/env python3
"""Check the recorded all-or-none refusal without changing guest output."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--work',type=Path,required=True);a=p.parse_args();r=a.raw.resolve();w=a.work.resolve();w.mkdir(parents=True,exist_ok=True)
plan=json.loads(gzip.decompress((r/'guest-checked/plan.json.gz').read_bytes()));plan['sessions'][0]['expect']=[{},{},{},{'errno':-125,'active_count':6}]
path=w/'refusal-check-plan.json';path.write_text(json.dumps(plan,indent=2));(r/'refusal-check-plan.json.gz').write_bytes(gzip.compress(path.read_bytes()))
argv=['python3','tools/rt.py','check','--plan',str(path),'--out',str(r/'guest-checked')];q=subprocess.run(argv,capture_output=True,text=True);(r/'verify-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout,q.stderr,flush=True);q.check_returncode()
