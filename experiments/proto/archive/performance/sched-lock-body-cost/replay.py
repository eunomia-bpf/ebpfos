#!/usr/bin/env python3
"""Freeze the selection condition; require byte-identical measured ELFs."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,shlex,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work';raw=out/'compiler-replay';raw.mkdir(exist_ok=True)
def command(n,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);(raw/(n+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode()
rt=ROOT/'.build/rt-scheduler-frontier-20261015-07';flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('build',['clang++-18',*flags,'-O2','-std=c++17','-I',rt/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE/'shape.cpp',rt/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'shape-replay']);rows=[]
for form in ['select','boolean','combined']:
 command(form+'-shape',[w/'shape-replay',w/'component-final.bc',form,w/(form+'-replay.bc')]);command(form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(form+'-replay.bc'),'-o',w/(form+'-replay.o')]);a=(w/(form+'.o')).read_bytes();b=(w/(form+'-replay.o')).read_bytes();assert a==b,form;rows.append(dict(form=form,bytes=len(a),sha256=hashlib.sha256(a).hexdigest(),replayed_ELF_identical=1))
(raw/'shape.cpp.gz').write_bytes(gzip.compress((HERE/'shape.cpp').read_bytes()))
with (HERE/'compiler-replay.csv').open('w') as f:
 t=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');t.writeheader();t.writerows(rows)
print('Condition freeze emits all three measured ELFs byte for byte')
