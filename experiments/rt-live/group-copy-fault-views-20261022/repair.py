#!/usr/bin/env python3
"""Rebuild the address-aware NULL pass, run its controls, then verify the finite batch again."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();t=w/'repair';t.mkdir(exist_ok=True)
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-1600:],q.stderr[-1800:],flush=True);q.check_returncode()
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes','analysis','transformutils','object','mc','mcparser','x86'],text=True))
run('null-pass-build',['clang++-18','-O2',*flags,'-std=c++17','-shared','-fPIC','-Wl,-z,defs','-Ikernel/tools/lib','-Ikernel/tools/include','tools/componentizer/idioms/checked_null_uses.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',t/'null-checks.so'])
for name in ['compiler-tools','runtime-tools']:
 target=t/name;target.mkdir(exist_ok=True)
 for old in (Path('/var/tmp/rt-credential-write-source-batches-20261022-01/repair')/name).iterdir():(target/old.name).symlink_to(t/'null-checks.so'if old.name=='null-checks.so'else old.resolve())
run('address-role-controls',['python3','tools/componentizer/idioms/test_native_null_roles.py','--plugin',t/'null-checks.so','--before-plugin','/var/tmp/rt-directory-cookie-source-batches-20261022-01/repair/compiler-tools/null-checks.so','--image','/var/tmp/rt-credential-write-source-batches-20261022-01/final-image/vmlinux','--input',w/'pipeline/entry/5/component/component-final.bc','--out',t/'controls'])
for path in (t/'controls').iterdir():
 if path.is_file()and path.suffix!='.bc':(r/('control-'+path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
run('repaired-source',['python3',Path(__file__).with_name('prepare.py'),'--work',w/'repaired','--out',r/'repaired','--tools',t])
