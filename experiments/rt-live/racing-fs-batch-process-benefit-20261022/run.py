#!/usr/bin/env python3
"""Measure per-process mapping versions alongside a concurrent shared-state probe."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();here=Path(__file__).resolve().parent
argv=['python3',str(here/'benefit_run.py'),'--work',str(w/'benefit'),'--out',str(r/'benefit'),'--guest-work',str(w/'benefit-guests'),'--prepared',str(r/'functions.json.gz')]
q=subprocess.run(argv,capture_output=True,text=True);(r/'combined-run-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(q.returncode,q.stdout[-1500:],q.stderr[-2000:],flush=True);q.check_returncode()
