#!/usr/bin/env python3
"""Build/load/dump only. No benchmark, attach or source invocation."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07';p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--form',default='base');p.add_argument('--build',action='store_true');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(exist_ok=True,parents=True);raw=out/a.form;raw.mkdir(exist_ok=True)
def command(n,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);(raw/(n+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr));q.check_returncode();return q.stdout
if a.build:
 rows=[]
 for n in ['component-final.bc','component.o','fields.tsv','native-abi.json','entry-sites.json']:
  data=(RT/'closed-component'/n).read_bytes();(w/n).write_bytes(data);rows.append(dict(source=str(RT/'closed-component'/n),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 (w/'base.o').write_bytes((w/'component.o').read_bytes());(w/'base.bc').write_bytes((w/'component-final.bc').read_bytes());(out/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));inc=['-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I',ROOT/'kernel/tools/include','-I',ROOT]
 for n in ['field_authority','field_authority_load']:command(n+'-build',['clang-18','-O2',*inc,'-c',ROOT/('tools/componentizer/idioms/'+n+'.c'),'-o',w/(n+'.o')])
 command('dump-build',['clang++-18','-static','-O2','-std=c++17',*inc,HERE/'dump.cpp',w/'field_authority.o',w/'field_authority_load.o',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'dump'])
helper=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);(raw/'dump.cpp.gz').write_bytes(gzip.compress((HERE/'dump.cpp').read_bytes()));(raw/'transport.py.gz').write_bytes(gzip.compress(helper.read_bytes()));image=RT/'coherent-substrate-image/arch/x86/boot/bzImage';files={'control':w/'dump',a.form+'.o':w/(a.form+'.o'),'fields.tsv':w/'fields.tsv'};t.guest(w/a.form,raw,image,files,'/control '+a.form+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n','dump');rc=gzip.decompress((raw/'dump/control.rc.gz').read_bytes()).strip();assert rc==b'0',rc;print(a.form+' load/dump complete;zero source calls and timings')
