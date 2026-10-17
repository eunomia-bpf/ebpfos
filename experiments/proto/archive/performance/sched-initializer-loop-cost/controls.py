#!/usr/bin/env python3
"""Refuse unknown or different trip counts before emitting a changed object."""
from pathlib import Path
import argparse,csv,gzip,json,shlex,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work';raw=out/'controls';raw.mkdir(exist_ok=True)
def command(label,args,expected=0):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));assert q.returncode==expected,(label,q.returncode,q.stderr);return q.stdout
flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('build',['clang++-18',*flags,'-O2','-std=c++17','-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE/'controls.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'controls']);rows=[]
for label in ['99','unknown']:
 command(label+'-input',[w/'controls',w/'component-final.bc',label,w/(label+'.bc')]);command(label+'-refusal',[w/'shape-replay',w/(label+'.bc'),'unroll4',w/(label+'-output.bc')],7);rows.append(dict(control=label,returncode=7,expected_refusal=1,executed=0))
with (HERE/'controls.csv').open('w') as f:c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
