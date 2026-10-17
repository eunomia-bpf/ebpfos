#!/usr/bin/env python3
"""Replay the existing complete-product recognizer on this linked source."""
from pathlib import Path
import argparse,csv,gzip,json,resource,shlex,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work';raw=out/'controls';raw.mkdir(exist_ok=True);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());args=list(map(str,['clang++-18',*flags,'-O2','-std=c++17','-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE / '../sched-cputime-body-cost/check.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'check']));q=subprocess.run(args,capture_output=True);(raw/'build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();records=[]
for mode in ['valid','bad-high','bad-low']:
 q=subprocess.run([w/'check',w/'component-final.bc',mode],capture_output=True);(raw/(mode+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));assert q.returncode==0 if mode=='valid' else q.returncode==-6 and b'u32 inputs do not prove the complete 64-bit product' in q.stderr;records.append(dict(control=mode,returncode=q.returncode,expected_result=1))
with (HERE/'controls.csv').open('w') as f:c=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');c.writeheader();c.writerows(records)
