#!/usr/bin/env python3
"""Rebuild the existing native-boundary pass with raw tuple status transport checks."""
import argparse,gzip,json,resource,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
def run(label,argv,expected=0):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)));(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-400:],q.stderr[-500:],flush=True);assert q.returncode==expected,(label,q.stderr)
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True))
run('controls-build',['clang++-18','-O2',*flags,'-std=c++17','-I.','tools/componentizer/native_set/test_user_write_results.cpp','-o',w/'user-write-controls'])
run('controls',[w/'user-write-controls'])
base=Path('/var/tmp/rt-group-copy-fault-views-20261022-01/repair')
for name in ['compiler-tools','runtime-tools']:
 folder=w/name;folder.mkdir(exist_ok=True)
 for old in (base/name).iterdir():
  if name=='compiler-tools'and old.name=='types.so':continue
  if not(folder/old.name).exists():(folder/old.name).symlink_to(old.resolve(),target_is_directory=old.is_dir())
build=json.loads(Path('results/p-empty-source-members-20261021/build-types-command.json').read_text());build[build.index('-o')+1]=str(w/'compiler-tools/types.so')
source=next(v for v in build if v.endswith('/tools/componentizer/btf_type_pass.cpp'));build[build.index(source)]=str(Path('tools/componentizer/btf_type_pass.cpp').resolve());run('types-build',build)

run('read-refusal-controls',['python3','tools/componentizer/native_set/test_register_results.py','--plugin',w/'compiler-tools/types.so','--image','/var/tmp/rt-credential-write-source-batches-20261022-01/final-image/vmlinux'])
