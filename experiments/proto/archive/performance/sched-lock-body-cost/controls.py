#!/usr/bin/env python3
from pathlib import Path
import argparse,csv,gzip,json,resource,shlex,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work';raw=out/'controls';raw.mkdir(exist_ok=True)
def command(n,args):
 q=subprocess.run(list(map(str,args)),capture_output=True);(raw/(n+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));return q
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());rt=ROOT/'.build/rt-scheduler-frontier-20261015-07';command('build',['clang++-18',*flags,'-O2','-std=c++17','-I',rt/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE/'controls.cpp',rt/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'controls']).check_returncode();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
for form in ['unknown','three']:
 command(form+'-input',[w/'controls',w/'component-final.bc',form,w/(form+'.bc')]).check_returncode();q=command(form+'-shape',[w/'shape',w/(form+'.bc'),'boolean',w/(form+'-unexpected.bc')]);assert q.returncode and b'expected one existing binary return range' in q.stderr;rows.append(dict(control=form,recognizer_refused=1,executed=0,reason='binary return range absent' if form=='unknown' else 'range admits value 2 whose low bit is not truth'))
with (HERE/'controls.csv').open('w') as f:
 t=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');t.writeheader();t.writerows(rows)
print('Both invalid Boolean-range inputs refused before emission')
