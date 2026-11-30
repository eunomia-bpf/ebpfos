#!/usr/bin/env python3
"""Reload only the two unchanged objects whose full diagnostics saturated."""
import argparse,gzip,importlib.util,json,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
CANONICAL=Path('/workspaces/canonical/20261006-2d3e88d9f')
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve();w=raw/'work'
 completion=json.loads(gzip.decompress((raw/'completion.json.gz').read_bytes()));assert completion['completed_loads']==6
 for i in [3,4]:
  assert gzip.decompress((raw/f'{i}.o.gz').read_bytes())==(w/f'{i}.o').read_bytes()
  assert len(gzip.decompress((raw/f'loads/{i}.verifier.gz').read_bytes()))==256*1024*1024-1
 for n in ['retry_stats.py','stats_load.cpp']:packed(raw/(n+'.gz'),(HERE/n).read_bytes())
 args=list(map(str,['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE / 'stats_load.cpp',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'loader-stats']))
 build=subprocess.run(args,capture_output=True);packed(raw/'stats-build.log.gz',json.dumps(dict(argv=args,rc=build.returncode)).encode()+b'\n'+build.stdout+build.stderr);build.check_returncode()
 original=(w/'loader').read_bytes();(w/'loader').write_bytes((w/'loader-stats').read_bytes());(raw/'work.tar.gz').rename(raw/'full-trace-work.tar.gz')
 path=ROOT/'archive/experiments/proto/atomic-or-retry-collapse/run.py';spec=importlib.util.spec_from_file_location('division_stats_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 try:
  for name,b in transport.guest(raw,w,ids=[3,4],label='stock-stats').items():packed(raw/'stats-loads'/(name+'.gz'),b)
  packed(raw/'stats-completion.json.gz',json.dumps(dict(objects=[3,4],completed_loads=2,kernel_log_level=4,bpf_executions=0)).encode());print('Two unchanged objects reloaded with stock statistics',flush=True)
 finally:
  (w/'loader').write_bytes(original)
  with tarfile.open(raw/'work.tar.gz','w:gz',dereference=False) as archive:archive.add(w,arcname='work')
if __name__=='__main__':main()
