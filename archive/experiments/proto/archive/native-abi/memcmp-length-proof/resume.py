#!/usr/bin/env python3
"""Reuse the compiled controls after an interrupted guest transport."""
import argparse,importlib.util,json,tarfile
from pathlib import Path
from run import HERE,ROOT,packed
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--label',required=True);a=p.parse_args()
 out=a.out.resolve();w=out/'work'
 transport=ROOT/'archive/experiments/proto/atomic-or-retry-collapse/run.py'
 spec=importlib.util.spec_from_file_location('transport',transport);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 for name,data in module.guest(out,w,ids=range(10),label=a.label).items():packed(out/'loads'/(name+'.gz'),data)
 with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
 packed(out/'completion.json.gz',json.dumps(dict(label=a.label,completed_loads=10,bpf_entry_executions=0)).encode())
 print('Ten completed stock controls retained',flush=True)
if __name__=='__main__':main()
