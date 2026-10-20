#!/usr/bin/env python3
"""Probe component-private SHA helper inlining through unchanged public exports."""
import argparse,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
p.add_argument('--source-run',type=Path);p.add_argument('--compiler',type=Path)
a=p.parse_args();command=[sys.executable,str(HERE.parent/'sha-no-unroll-20261020/run.py'),'--out',str(a.out),'--owned-inline','--repeats','2','--report-dir',str(HERE)]
for flag in ['source_run','compiler']:
 value=getattr(a,flag)
 if value:command+=['--'+flag.replace('_','-'),str(value)]
subprocess.run(command,check=True)
