#!/usr/bin/env python3
"""Construct wrong loop recurrences with C++, then require real refusals."""
from pathlib import Path
import argparse,gzip,json,shlex,subprocess
HERE=Path(__file__).resolve().parent;p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=a.out.resolve();w=r/'work';flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','analysis','irreader','bitwriter'],text=True))
def run(name,args,success=True):
 args=list(map(str,args));result=subprocess.run(args,capture_output=True);(r/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
 if success:result.check_returncode()
 return result
run('controls-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'controls.cpp','-o',w/'controls']);run('controls-extract',['llvm-extract-18','--func=cputime_adjust',w/'baseline.bc','-o',w/'control-source.bc']);rows=[]
for mode in ['trip-count','subtraction','carry','bit-initial','bit-order','effect','live-out']:
 run(mode+'-mutate',[w/'controls',w/'control-source.bc',mode,w/(mode+'.bc')]);result=run(mode+'-refusal',[w/'shape',w/(mode+'.bc'),w/'helper.bc',w/(mode+'-unexpected.bc')],False);assert result.returncode and not (w/(mode+'-unexpected.bc')).exists(),mode;rows.append(dict(control=mode,returncode=result.returncode,refused_before_emission=True,diagnostic=(result.stdout+result.stderr).decode().splitlines()[0]))
(r/'controls.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));print('Seven wrong/effectful recurrences refused before emission')
