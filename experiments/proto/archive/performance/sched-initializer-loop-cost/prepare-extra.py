#!/usr/bin/env python3
"""Prepare exact post-inline source declarations before normal verification."""
from pathlib import Path
import argparse,gzip,json,subprocess,shlex
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work';raw=out/'inline-preparation';raw.mkdir(exist_ok=True)
def command(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
command('declarations-build',['clang++-18','-O2','-std=c++17',HERE/'declarations.cpp','-o',w/'declarations'])
flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('shape-replay-build',['clang++-18',*flags,'-O2','-std=c++17','-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE/'shape.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'shape-replay'])
for form in ['base','unroll4','full','combined']:
 parents=command(form+'-shape-replay',[w/'shape-replay',w/'component-final.bc',form,w/(form+'-replay.bc')]);(w/(form+'.parents')).write_bytes(parents);command(form+'-emit-replay',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(form+'-replay.bc'),'-o',w/(form+'-replay.o')]);assert (w/(form+'-replay.o')).read_bytes()==(w/(form+'.o')).read_bytes()
command('actual-final-writes',[RT/'tools/field-tool-published','--input',w/'combined.bc','--btf',ROOT/'.build/p-native-binding-bulk-20261014/timed-context/image-02/vmlinux','--table',w/'combined.scalar.tsv','--report',w/'combined.writes.tsv','--load-table',w/'combined.final-fields.tsv'])
added=command('merge-source-writes',[w/'declarations',w/'fields.tsv',w/'combined.final-fields.tsv',w/'combined.parents',w/'combined.fields.tsv']);(raw/'added.tsv.gz').write_bytes(gzip.compress(added))
inc=['-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I',w,'-I',ROOT]
for name in ['control','context']:command(name+'-build',['clang++-18','-static','-O2','-std=c++17',*inc,HERE/(name+'.cpp'),w/'field_authority.o',w/'field_authority_load.o',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/name])
print(added.decode())
