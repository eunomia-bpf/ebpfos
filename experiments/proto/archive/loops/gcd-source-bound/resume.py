#!/usr/bin/env python3
"""Recover only interrupted stock transport from saved, already verified objects."""
import argparse,gzip,importlib.util,json,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();out=a.raw.resolve();w=out/'work'
 path=ROOT/'experiments/proto/atomic-or-retry-collapse/run.py';spec=importlib.util.spec_from_file_location('gcd_resume_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 packed(out/'resume.py.gz',(HERE / 'resume.py').read_bytes());packed(out/'resume-transport.py.gz',path.read_bytes())
 try:
  for name,b in transport.guest(out,w,ids=range(5),label='stock-retry').items():packed(out/'loads'/(name+'.gz'),b)
  assert all((out/f'loads/{i}.json.gz').exists() for i in range(5));packed(out/'completion.json.gz',json.dumps(dict(completed_loads=5,native_executors=1,bpf_executions=0,stock_label='stock-retry')).encode());print('Five saved-object stock loads and complete transport recovered',flush=True)
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
if __name__=='__main__':main()
