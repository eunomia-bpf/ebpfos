#!/usr/bin/env python3
"""Measure the same typed calls with 3, 64 or 512 immutable metadata entries."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,resource,shutil,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());CANON=Path('/workspaces/canonical/20261006-2d3e88d9f');NATIVE=ROOT/'.build/kvm-test-kernel-x86_64'
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--guard-raw',type=Path,default=ROOT/'results/proto-btf-file-dispatch-20261015-10');a=p.parse_args();out=a.out.resolve();out.mkdir();w=out/'work';w.mkdir()
 def command(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(out/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-3500:])
  return r.stdout
 try:
  for name in ('run.py','probe.c','caller.bpf.c','control.cpp','abi.h'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
  # Reuse the published narrow source-site inspection, not another IR scan.
  packed(out/'sites.json.gz',gzip.decompress((a.guard_raw/'sites.json.gz').read_bytes()))
  mod=w/'module';mod.mkdir()
  for name in ('probe.c','abi.h'):shutil.copyfile(HERE/name,mod/name)
  # Symbol names are setup metadata, not transformed source or copied BTF.
  exports=[]
  for line in (NATIVE/'Module.symvers').read_text().splitlines():
   fields=line.split()
   if len(fields)>=4 and fields[2]=='vmlinux':exports.append(fields[1])
  exports=sorted(set(exports))
  header='static const char * const export_candidates[] __initconst={\n'+''.join(json.dumps(name)+',\n' for name in exports)+'};\n'
  (mod/'export_candidates.h').write_text(header);packed(out/'export_candidates.h.gz',header.encode())
  for name in ('checked_dispatch.c','checked_dispatch_types.h'):
   data=gzip.decompress((a.guard_raw/(name+'.gz')).read_bytes());(mod/name).write_bytes(data);packed(out/(name+'.gz'),data)
  (mod/'Makefile').write_text('obj-m += probe.o\n');command('module-build',['make','-C',ROOT/'kernel','O='+str(NATIVE),'M='+str(mod),'modules','-j2']);packed(out/'probe.ko.gz',(mod/'probe.ko').read_bytes());command('module-disassembly',['objdump','-dr',mod/'probe.o']);command('module-sections',['readelf','-SW',mod/'probe.ko'])
  command('caller-build',['clang-18','-target','bpf','-O2','-g','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu','-c',HERE/'caller.bpf.c','-o',w/'caller.o']);packed(out/'caller.o.gz',(w/'caller.o').read_bytes())
  command('control-build',['clang++-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'control.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control']);packed(out/'control.gz',(w/'control').read_bytes())
  path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';packed(out/'transport.py.gz',path.read_bytes());spec=importlib.util.spec_from_file_location('transport',path);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
  image=NATIVE/'arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),kernel_source=subprocess.check_output(['git','-C',ROOT/'kernel','rev-parse','HEAD'],text=True).strip(),guard_raw=str(a.guard_raw),scope='Same module, BPF caller and controller; only immutable active metadata count varies 3/64/512; separate original native controls; unchanged verifier')).encode())
  base=['/bin/busybox mkdir /fixture','/bin/busybox mount -t ramfs ramfs /fixture','/bin/busybox touch /fixture/alpha /fixture/beta /fixture/gamma']
  for key,symbol in [('get_btf','bpf_get_btf_vmlinux'),('name','btf_name_by_offset'),('nr','btf_nr_types'),('core','core_kernel_text'),('symbol_lookup','kallsyms_lookup'),('lookup_name','kallsyms_lookup_name')]:base.append(key+"_address=$(/bin/busybox awk '$3==\""+symbol+"\"{print \"0x\"$1}' /proc/kallsyms)")
  for label,count in (('native',3),('index3',3),('index64',64),('index512',512)):
   init='/bin/busybox insmod /probe.ko entries='+str(count)+' '+' '.join(key+'_address="$'+key+'_address"' for key in ('get_btf','name','nr','core','symbol_lookup','lookup_name'))+' > /output/module.log 2>&1'
   commands=base+[init,'echo $? > /output/module.rc','/control '+('native' if label=='native' else 'compiled')+' > /output/cases.csv 2> /output/control.log','echo $? > /output/control.rc']
   t.guest(out,w,image,{'control':w/'control','caller.o':w/'caller.o','probe.ko':mod/'probe.ko'},'\n'.join(commands),label)
   for name in ('module','control'):assert gzip.decompress((out/label/(name+'.rc.gz')).read_bytes()).strip()==b'0',label+' '+name
   print(label+' KVM complete',flush=True)
 except BaseException:packed(out/'failure.log.gz',traceback.format_exc().encode());raise
 finally:shutil.rmtree(w)
if __name__=='__main__':main()
