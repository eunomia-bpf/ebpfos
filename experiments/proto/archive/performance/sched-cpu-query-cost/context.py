#!/usr/bin/env python3
"""Apply the measured rule to RT's current object and check its real context."""
from pathlib import Path
from borrow import recover,HANDOFF
import argparse,gzip,hashlib,importlib.util,json,shlex,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';r=out/('rt-context-%02d'%(len(list(out.glob('rt-context-*')))+1));r.mkdir();rw=w/r.name;rw.mkdir()
 def command(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);pack(r/(label+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
 try:
  RT,native_btf=recover(out)
  pack(r/'context.py.gz',Path(__file__).read_bytes());pack(r/'context.cpp.gz',(HERE/'context.cpp').read_bytes());pack(r/'shape.cpp.gz',(HERE/'shape.cpp').read_bytes());inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];lib=RT/'kernel-source/tools/lib/bpf/libbpf.a'
  flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('shape-build',['clang++-18',*flags,'-O2','-std=c++17',HERE/'shape.cpp','-o',rw/'shape'])
  command('control-build',['clang++-18','-O2','-std=c++17','-static',*inc,'-I',ROOT,HERE/'context.cpp',w/'field_authority.o',w/'field_authority_load.o',lib,'-lelf','-lz','-lzstd','-o',rw/'control'])
  inputs={'base.o':RT/'entry-component/component.o','fields.tsv':RT/'entry-component/fields.tsv','source':RT/'entry-component/component-final.bc','image':HANDOFF/'arch/x86/boot/bzImage'}
  pack(r/'inputs.json.gz',json.dumps({k:dict(path=str(v),sha256=hashlib.sha256(v.read_bytes()).hexdigest()) for k,v in inputs.items()}).encode())
  for mode in ['packet']:
   command(mode+'-shape',[rw/'shape',inputs['source'],mode,rw/(mode+'.bc')]);command(mode+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',rw/(mode+'.bc'),'-o',rw/(mode+'.o')]);pack(r/(mode+'.o.gz'),(rw/(mode+'.o')).read_bytes())
  helper=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);body=helper.read_text().replace('for attempt in 1 2 3 4 5 6 7 8 9 10; do','for attempt in $(/bin/busybox seq 1 60); do');exec(compile(body,str(helper),'exec'),t.__dict__);pack(r/'transport.py.gz',body.encode());files={'control':rw/'control','base.o':inputs['base.o'],'fields.tsv':inputs['fields.tsv'],**{mode+'.o':rw/(mode+'.o') for mode in ['packet']}}
  t.guest(rw,r,inputs['image'],files,'/control __accumulate_pelt_segments > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n','context');assert gzip.decompress((r/'context/control.rc.gz').read_bytes()).strip()==b'0';print('RT current full object checked in native-entry context; no entries published',flush=True)
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
