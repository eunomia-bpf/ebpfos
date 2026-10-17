#!/usr/bin/env python3
"""Add diagnostic native callers to RT's retained machine object, once."""
from pathlib import Path
from borrow import recover
import argparse,gzip,json,shlex,subprocess,tarfile,traceback,re
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
BASE=Path('/var/tmp/sc-native-inline-cr4-20261012/image')
RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
def pack(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';r=out/('image-build-%02d'%(len(list(out.glob('image-build-*')))+1));r.mkdir()
 def command(label,args,**kwargs):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,**kwargs);pack(r/(label+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
 try:
  RT,native_btf=recover(out)
  for name in ['carrier.c','image.py','abi.h','retain_btf.cpp']:pack(r/(name+'.gz'),(HERE/name).read_bytes())
  tool=w/'pahole'
  if not tool.exists():tool.write_bytes(gzip.decompress((ROOT/'results/rt-rseq-switch-image-20261014-02/pahole.gz').read_bytes()));tool.chmod(0o755)
  command('pahole-version',[tool,'--version'])
  # This is a derived RT machine object, not another canonical image/IR/BTF.
  # RT already retains it; keep only one temporary extraction for this link.
  with tarfile.open(ROOT/'results/rt-scheduler-transport-20261015-03/retained-step.tar.gz','r:gz') as archive:
   for member in archive:
    if member.name=='native-build/image/vmlinux.o' and not (w/'rt-machine.o').exists():(w/'rt-machine.o').write_bytes(archive.extractfile(member).read())
    if member.name=='transport-native.def':(w/'transport-native.def').write_bytes(archive.extractfile(member).read())
  flags=shlex.split((BASE/'kernel/ebpfos/.native_set.o.cmd').read_text().splitlines()[0].split(':=',1)[1]);flags=[x for x in flags if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,','-flto','-fsplit-lto-unit'))];flags[flags.index('-o')+1]=str(w/'builtin.o');flags[-1]=str(HERE/'carrier.c');flags.extend(['-g0','-fno-lto','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-I'+str(w),'-I'+str(HERE)])
  command('carrier-compile',flags,cwd=BASE)
  sections=command('sections',['readelf','-SW',w/'builtin.o']).decode();names=re.findall(r'\] (\.initcall6\.init\.\.[^ ]+) ',sections);assert len(names)==1
  command('initcall-placement',['llvm-objcopy-18','--rename-section',names[0]+'=.initcall6.init',w/'builtin.o'])
  command('aggregate',['ld.lld-18','--threads=1','-m','elf_x86_64','-r',w/'rt-machine.o',w/'builtin.o','-o',w/'with-carrier.o'])
  command('objtool',[BASE/'tools/objtool/objtool','--hacks=jump_label','--hacks=noinstr','--ibt','--mcount','--mnop','--static-call','--uaccess','--link',w/'with-carrier.o'])
  image=w/('measurement-image-%02d'%len(list(out.glob('image-build-*'))))
  # The normal retained-image helper reapplies VAR alias normalization. That
  # changes RT's already checked nominal writer types. Preserve its BTF here;
  # the added -g0 diagnostic has no new exported BTF interface or storage.
  # Use the exact retained image linker after the live helper changed.
  helper=gzip.decompress((ROOT/'results/proto-sched-selector-body-cost-20261015-01/image-build-02/image-helper.py.gz').read_bytes()).decode()
  helper=helper.replace(str(ROOT/'experiments/proto/archive/performance/sched-selector-body-cost/retain_btf.cpp'),str(HERE/'retain_btf.cpp'))
  helper=helper.replace('str(btf_source.resolve())','str(btf_source)').replace('str(args.btf_source.resolve())','str(args.btf_source)')
  retained=w/'retain-contract-image.py';retained.write_text(helper);pack(r/'image-helper.py.gz',helper.encode())
  command('image',['python3',retained,'--base',BASE,'--source',ROOT/'kernel','--native-set',w/'transport-native.def','--machine-object',w/'with-carrier.o','--btf-source',native_btf,'--output',image,'--raw',r/'link','--pahole',tool])
  pack(out/'measurement-image.json.gz',json.dumps(dict(image=str(image),rt_image=str(RT/'native-build/image'),fixture_only=True)).encode())
  pack(out/'builtin-disassembly.log.gz',command('disassembly',['objdump','-drw',w/'builtin.o']));print('Built-in diagnostic image ready; no BPF source or verifier changes',flush=True)
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
