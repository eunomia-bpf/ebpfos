#!/usr/bin/env python3
"""Build the iterator cleanup repair and compare the observed lifetime case."""
import argparse, gzip, json, shlex, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--work',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args();w=a.work.resolve();r=a.out.resolve()
w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
def run(label,argv,expected=0):
    argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
    (r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
    print(label,q.returncode,q.stdout,q.stderr[-1400:],flush=True)
    assert q.returncode==expected,(label,q.stderr)
    return q.stdout+q.stderr
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','asmparser','passes','object'],text=True))
base=['clang++-18',*flags,'-std=c++17','-O2','-I','tools/componentizer/idioms']
header='tools/componentizer/idioms/checked_loop_iterator_state.h'
old=w/'before';old.mkdir(exist_ok=True)
(old/'checked_loop_iterator_state.h').write_bytes(subprocess.check_output(['git','show','5d44cf53d:'+header]))
test=Path('tools/componentizer/idioms/test_checked_loop_iterator_state.cpp').read_text()
(old/'controls.cpp').write_text(test.replace('#include "checked_loop_iterator_state.h"','#include "'+str(old/'checked_loop_iterator_state.h')+'"'))
run('cleanup-before-build',[*base,old/'controls.cpp','-o',old/'controls'])
assert 'lifetime-marked wrong liveness' in run('cleanup-before',[old/'controls'],3)
run('cleanup-controls-build',[*base,'tools/componentizer/idioms/test_checked_loop_iterator_state.cpp','-o',w/'cleanup-controls'])
assert 'COMPLETED,14,errors,0' in run('cleanup-controls',[w/'cleanup-controls'])
run('cleanup-pass-build',[*base,'-I','kernel/tools/lib','-I','kernel/tools/include','-fPIC','-shared','tools/componentizer/idioms/checked_null_uses.cpp','/usr/lib/x86_64-linux-gnu/libbpf.so.1','-o',w/'null-checks.so'])
run('btf-order-build',['clang++-18','-O2','-Wall','-Wextra','-Werror','-I','kernel/tools/lib','-I','kernel/tools/include',Path(__file__).with_name('btf-order.cpp'),'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'btf-order'])
run('btf-order',[w/'btf-order','.build/rt-credential-batches-20261020-01/framework-image-final/vmlinux'])
