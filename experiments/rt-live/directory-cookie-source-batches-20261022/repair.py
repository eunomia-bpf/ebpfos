#!/usr/bin/env python3
"""Build the checked reader closure compiler, then repeat source and KVM cuts."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--phase',default='readers');a=p.parse_args()
w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
s=Path(__file__).resolve().parent
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True).split()
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
 (r/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
 print(label,q.returncode,q.stdout[-1800:],q.stderr[-1800:],flush=True);q.check_returncode()
for label,source,name in [('old-controls','tools/componentizer/component_link/test_native_query_scopes.cpp','scope-test'),('reader-controls','tools/componentizer/component_link/test_native_reader_scopes.cpp','reader-test'),('driver','tools/componentizer/whole_kernel/batch_driver.cpp','component-driver-current')]:
 run(label+'-build',['clang++-18','-O2',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include',source,'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',w/name])
 if label!='driver':run(label,[w/name])
kit=w/'compiler-tools';kit.mkdir(exist_ok=True)
for entry in Path('/var/tmp/rt-inode-links-source-batches-20261022-01/compiler/read-once-compiler-tools').iterdir():
 target=(w/'component-driver-current')if entry.name=='driver'else entry.resolve()
 link=kit/entry.name
 if not link.exists():link.symlink_to(target)
runtime_kit=w/'runtime-tools';runtime_kit.mkdir(exist_ok=True)
for entry in Path('/var/tmp/rt-directory-mutation-source-batches-20261022-01/compiler/result-tools').iterdir():
 target=(w/'component-driver-current')if entry.name=='component-driver-current'else entry.resolve()
 link=runtime_kit/entry.name
 if not link.exists():link.symlink_to(target)
run(a.phase+'-prepare',['python3',s/'prepare.py','--work',w/(a.phase+'-compiler'),'--out',r/a.phase,'--compiler-tools',kit,'--runtime-tools',runtime_kit])
driver_log=gzip.decompress((r/a.phase/'pipeline/entry/1/component/driver.log.gz').read_bytes()).decode()
assert 'NATIVE_QUERY_RCU generic_llseek_cookie' in driver_log,driver_log
run(a.phase+'-publish',['python3',s/'run.py','--work',w/(a.phase+'-publication'),'--out',r/a.phase,'--prepared',r/a.phase/'functions.json.gz','--guest-work',w/(a.phase+'-guests')])
run('seek-caller-command',['llvm-objdump-18','-d','--no-show-raw-insn','--disassemble-symbols=proc_dir_llseek','.build/rt-credential-batches-20261020-01/framework-image-final/vmlinux'])
caller=json.loads(gzip.decompress((r/'seek-caller-command.json.gz').read_bytes()))
(r/'seek-caller.disassembly.gz').write_bytes(gzip.compress(caller['stdout'].encode()))
