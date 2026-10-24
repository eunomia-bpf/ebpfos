#!/usr/bin/env python3
"""Refresh the checked-null pass in both toolkits and retain its existing controls."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-1200:],q.stderr[-1500:],flush=True);q.check_returncode()
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','analysis','transformutils','object','mc','mcparser','x86'],text=True))
run('null-pass-build',['clang++-18','-O2',*flags,'-std=c++17','-shared','-fPIC','-Wl,-z,defs','-Ikernel/tools/lib','-Ikernel/tools/include','tools/componentizer/idioms/checked_null_uses.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',w/'null-checks.so'])
for name,base in [('compiler-tools',Path('/var/tmp/rt-directory-cookie-source-batches-20261022-01/repair/compiler-tools')),('runtime-tools',Path('/var/tmp/rt-directory-cookie-source-batches-20261022-01/repair/runtime-tools'))]:
 target=w/name;target.mkdir(exist_ok=True)
 for old in base.iterdir():(target/old.name).symlink_to((w/'null-checks.so')if old.name=='null-checks.so'else old.resolve())
run('native-null-role-controls',['python3','tools/componentizer/idioms/test_native_null_roles.py','--plugin',w/'null-checks.so','--before-plugin','/var/tmp/rt-directory-cookie-source-batches-20261022-01/repair/compiler-tools/null-checks.so','--image',w.parent/'final-image/vmlinux','--input',w.parent/'compiler/registered-pipeline/compile/1/percpu-bounds.bc','--out',w/'controls'])
for q in(w/'controls').iterdir():
 if q.is_file()and q.suffix not in ['.bc']:(r/(q.name+'.gz')).write_bytes(gzip.compress(q.read_bytes()))
