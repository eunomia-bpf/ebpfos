#!/usr/bin/env python3
"""Scope nonblocking atomic entry bodies in source admission and publication."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--tag',default='read-once');a=p.parse_args()
w=a.work.resolve();r=a.out.resolve();kit=w/(a.tag+'-tools');kit.mkdir(parents=True,exist_ok=True)
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 (r/(a.tag+'-'+label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-1500:],q.stderr[-2000:],flush=True);q.check_returncode()
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','asmparser'],text=True))
run('scoped-test-build',['clang++-18','-O2',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include','tools/componentizer/component_link/test_native_query_scopes.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',kit/'scope-test'])
run('scoped-test',[kit/'scope-test'])
build=json.loads(gzip.decompress(Path('results/rt-pty-flag-source-batches-20261021-01/writer-driver-build-command.json.gz').read_bytes()))['argv'];build[build.index('-o')+1]=str(kit/'component-driver-current');run('scoped-driver-build',build)
argv=json.loads(gzip.decompress((r/'pipeline-command.json.gz').read_bytes()))['argv']
old=Path(argv[argv.index('--runtime-tools')+1])
for path in old.iterdir():
 if path.name not in ['component-driver-current','scope-test'] and not(kit/path.name).exists():(kit/path.name).symlink_to(path.resolve())
compiler=w/(a.tag+'-compiler-tools');compiler.mkdir(exist_ok=True);old=Path(argv[argv.index('--compiler-tools')+1])
for path in old.iterdir():(compiler/path.name).symlink_to(kit/'component-driver-current'if path.name=='driver'else path.resolve())
for flag,val in [('--runtime-tools',kit),('--compiler-tools',compiler),('--work',w/(a.tag+'-pipeline')),('--out',r/(a.tag+'-pipeline'))]:argv[argv.index(flag)+1]=str(val)
run('scoped-prepare',argv)
(r/(a.tag+'-functions.json.gz')).write_bytes((r/(a.tag+'-pipeline/prepared.json.gz')).read_bytes())
print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in json.loads(gzip.decompress((r/(a.tag+'-functions.json.gz')).read_bytes()))]),flush=True)
