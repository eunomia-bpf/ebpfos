#!/usr/bin/env python3
"""Prepare a terminal callbacks with unused address inputs from retained compiler units."""
import argparse,gzip,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();w=a.work.resolve();r=a.out.resolve()
w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
u=w/'units';u.mkdir(exist_ok=True);manifest=[]
for ident,name in [(17578,'hung_up_tty_read'),(17579,'hung_up_tty_write'),(17580,'hung_up_tty_poll'),(17581,'hung_up_tty_ioctl'),(17584,'hung_up_tty_fasync')]:
 raw=Path(f'results/p-required-entry-spans-20261021/after/units/{ident}.bc.gz').read_bytes()
 ir=gzip.decompress(raw);(u/f'{ident}.bc').write_bytes(ir);(r/f'{ident}-input.bc.gz').write_bytes(raw)
 manifest.append(dict(id=ident,function=name,module='kernel',status='retained',ir_sha256=hashlib.sha256(ir).hexdigest()))
(w/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()))
argv=json.loads(gzip.decompress(Path('results/rt-field-record-batches-20261020-01/prepare-command.json.gz').read_bytes()))['argv']
tools=w/'query-tools';tools.mkdir(exist_ok=True)
for source in Path('.build/rt-directory-entry-batches-20261021-01/query-tools').resolve().iterdir():
 if source.name not in ['entry-abi','register-entry','register-entry-tested']and not(tools/source.name).exists():(tools/source.name).symlink_to(source.resolve())
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','support','bitwriter','passes','ipo','linker'],text=True).split()
for source,name in [('register_entry','register-entry'),('entry_abi','entry-abi')]:
 build=['clang++-18',f'tools/componentizer/component_link/{source}.cpp','-Ikernel/include/uapi','-Ikernel/tools/lib','-Ikernel/tools/include',*flags,'-std=c++17','-fexceptions','-O2','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',str(tools/name)]
 q=subprocess.run(build,capture_output=True,text=True);(r/(name+'-build-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=build,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));q.check_returncode()
if not(tools/'register-entry-tested').exists():(tools/'register-entry-tested').symlink_to(tools/'register-entry')
for flag,value in [('--manifest',w/'manifest.json.gz'),('--units',u),('--native-pass',Path('.build/rt-scheduler-state-batches-20261021-01/types.so').resolve()),('--tools',tools),('--work',w/'wave-final'),('--out',r/'wave-final')]:
 argv[argv.index(flag)+1]=str(value)
argv+=['--component-linker',str(Path('.build/p-required-entry-spans-20261021/after-compiler/linker').resolve())]
if '--register-entry'in argv:argv[argv.index('--register-entry')+1]=str(tools/'register-entry')
else:argv+=['--register-entry',str(tools/'register-entry')]
q=subprocess.run(argv,capture_output=True,text=True)
(r/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()))
print(q.stdout[-2000:],q.stderr[-3000:]);q.check_returncode()
(r/'functions.json.gz').write_bytes((r/'wave-final/functions.json.gz').read_bytes())
records=json.loads(gzip.decompress((r/'functions.json.gz').read_bytes()))
print(json.dumps([dict(function=v['function'],status=v['status'],reason=v.get('reason'))for v in records]))
