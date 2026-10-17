#!/usr/bin/env python3
"""Run C++ source-operation readback for every changed compilation unit."""
import argparse,gzip,json,subprocess,shlex
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
r=a.out.resolve();w=r/'work/audit';w.mkdir(exist_ok=True);root=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file())
identity=json.load(gzip.open(r/'identity.json.gz','rt'));frozen=r/'work/sources'/identity['frozen']['git']
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader'],text=True))
cmd=['clang++-18','-O2',*flags,'-std=c++17','-I'+str(frozen),'-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),str(Path(__file__).with_suffix('.cpp')),'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',str(w/'audit')]
x=subprocess.run(cmd,capture_output=True);(r/'audit-build.gz').write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=x.returncode)).encode()+b'\n'+x.stdout+x.stderr,mtime=0));x.check_returncode();rows=[]
for receipt in sorted((r/'rows').glob('*')):
 row=json.load(gzip.open(receipt,'rt'))
 if not row['changed']:continue
 for arm,source in [('before','before-units'),('after','units')]:(w/(arm+'.bc')).write_bytes(gzip.decompress((r/source/(str(row['id'])+'.bc.gz')).read_bytes()))
 x=subprocess.run([w/'audit',w/'before.bc',w/'after.bc',identity['frozen']['kernel_build']+'/vmlinux'],capture_output=True)
 (r/'audit').mkdir(exist_ok=True);(r/'audit'/(str(row['id'])+'.gz')).write_bytes(gzip.compress(x.stdout+x.stderr,mtime=0));x.check_returncode();rows.append(dict(id=row['id'],function=row['function'],**json.loads(x.stdout)))
(r/'operation-preservation.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0));print('Preserved source operation descriptions in',len(rows),'units')
