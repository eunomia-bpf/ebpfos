#!/usr/bin/env python3
"""Reload only the final single-step object whose emitted BTF changed."""
import argparse,gzip,importlib.util,json,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work'
 packed(out/'final_load.py.gz',Path(__file__).read_bytes())
 source=ROOT/'experiments/proto/atomic-or-retry-collapse/run.py';spec=importlib.util.spec_from_file_location('transport',source);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 try:
  for name,data in transport.guest(out,w,ids=[2],label='stock-final').items():packed(out/'final-loads'/(name+'.gz'),data)
  packed(out/'final-load-completion.json.gz',json.dumps(dict(completed_loads=1,bpf_entry_executions=0)).encode())
 finally:
  with tarfile.open(out/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
if __name__=='__main__':main()
