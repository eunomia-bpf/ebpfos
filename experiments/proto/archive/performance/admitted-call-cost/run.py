#!/usr/bin/env python3
"""Focused call-cost study; native and admitted BPF run in separate KVM guests."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,json,resource,shlex,shutil,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());CANON=Path('/workspaces/canonical/20261006-2d3e88d9f');NATIVE=ROOT/'.build/kvm-test-kernel-x86_64'
NAMES='hex_to_bin _bin2bcd _bcd2bin int_pow prandom_u32_state kstrtobool lcm lcm_not_zero intlog10 strlen strnlen strcmp strncmp strchr strrchr strncasecmp skip_spaces strspn strcspn strnchr strpbrk'.split()
def packed(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','admit','native','compiled'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True)
 attempts=out/'attempts';attempts.mkdir(exist_ok=True);receipt=attempts/(str(len(list(attempts.iterdir()))+1).zfill(2)+'-'+a.stage);receipt.mkdir()
 for name in ('run.py','shape.cpp','control.cpp','probe.c','bench.c','dispatch.bpf.c','abi.h'):packed(receipt/(name+'.gz'),(HERE/name).read_bytes())
 def command(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);packed(receipt/(label+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-3000:])
  return r.stdout
 try:
  if a.stage=='build':
   for name in ('checked_dispatch.c','checked_dispatch_types.h'):
    if not (out/(name+'.gz')).exists():packed(out/(name+'.gz'),gzip.decompress((ROOT/'results/proto-btf-file-dispatch-20261015-10'/(name+'.gz')).read_bytes()))
   if (out/'source.bc.gz').exists():(w/'source.bc').write_bytes(gzip.decompress((out/'source.bc.gz').read_bytes()))
   else:
    command('source-extract',['llvm-extract-18','--rfunc=^('+'|'.join(NAMES)+')$','--keep-const-init',CANON/'linked-ir.bc','-o',w/'selected.bc'])
    command('source-prune',['opt-18','--strip-debug','-passes=internalize,globaldce','--internalize-public-api-list='+','.join(NAMES),w/'selected.bc','-o',w/'source.bc']);(w/'selected.bc').unlink();packed(out/'source.bc.gz',(w/'source.bc').read_bytes())
   packed(out/'cut.cpp.gz',(HERE / '../../loops/integer-parser-verified-steps/shape.cpp').read_bytes())
   command('compiler',['clang-18','--version']);flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','analysis','linker'],text=True))
   command('shape-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'shape.cpp','-o',w/'shape'])
   inc=['-I',HERE,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I','/usr/include/x86_64-linux-gnu']
   native=[];manifest=[]
   for i in range(21):
    path=w/f'native-{i}.bc';command(f'native-wrapper-{i}',['clang-18','-O2','-g','-fshort-wchar','-fno-stack-protector','-fno-vectorize','-fno-slp-vectorize','-mno-red-zone','-DINDEX='+str(i),*inc,'-emit-llvm','-c',HERE/'bench.c','-o',path]);native.append(path)
    variants=['base']+(['direct'] if i>=9 else [])+(['group16','unsplit'] if i>=17 else [])+(['plain'] if i in (4,5) else [])
    for variant in variants:
     stem=f'{i}-{variant}';root=w/(stem+'-root.bc');shaped=w/(stem+'-shape.bc');final=w/(stem+'.bc');obj=w/(stem+'.o')
     command(stem+'-wrapper',['clang-18','-target','bpf','-O2','-g','-fshort-wchar','-DBPF','-DINDEX='+str(i),'-DDIRECT='+str(int(variant=='direct')),*inc,'-emit-llvm','-c',HERE/'bench.c','-o',root])
     command(stem+'-shape',[w/'shape',w/'source.bc','bpf',i,variant,shaped,root]);command(stem+'-opt',['opt-18','-passes=always-inline,globaldce',shaped,'-o',final]);command(stem+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',final,'-o',obj]);packed(out/'objects'/(stem+'.o.gz'),obj.read_bytes());packed(out/'ir'/(stem+'.ll.gz'),command(stem+'-ir',['llvm-dis-18',final,'-o','-']));manifest.append([i,variant,'/'+stem+'.o'])
   command('native-shape',[w/'shape',w/'source.bc','native',0,'base',w/'native.bc',*native]);command('native-opt',['opt-18','--strip-debug','-passes=always-inline,globaldce',w/'native.bc','-o',w/'native-final.bc']);command('native-codegen',['llc-18','-mtriple=x86_64-linux-gnu','-code-model=kernel','-relocation-model=static','-mattr=-sse,-sse2,-mmx','-filetype=obj',w/'native-final.bc','-o',w/'native.o']);packed(out/'native.o.gz',(w/'native.o').read_bytes());command('native-disassembly',['objdump','-drw',w/'native.o'])
   for i in range(21,24):
    for variant,mode in [('indexed',0),('bound',1),('linear',2)]:
     stem=f'{i}-{variant}';obj=w/(stem+'.o');command(stem+'-build',['clang-18','-target','bpf','-O2','-g','-DINDEX='+str(i),'-DMODE='+str(mode),*inc,'-c',HERE/'dispatch.bpf.c','-o',obj]);packed(out/'objects'/(stem+'.o.gz'),obj.read_bytes());manifest.append([i,variant,'/'+stem+'.o'])
   with (w/'manifest.csv').open('w') as f:writer=csv.writer(f,lineterminator='\n');writer.writerow(['id','variant','path']);writer.writerows(manifest)
   packed(out/'manifest.csv.gz',(w/'manifest.csv').read_bytes())
   mod=w/'module';mod.mkdir(exist_ok=True)
   for name in ('probe.c','abi.h'):shutil.copyfile(HERE/name,mod/name)
   shutil.copyfile(w/'native.o',mod/'native_blob.o')
   for name in ('checked_dispatch.c','checked_dispatch_types.h'):
    data=gzip.decompress((out/(name+'.gz')).read_bytes());(mod/name).write_bytes(data);packed(out/(name+'.gz'),data)
   (mod/'Makefile').write_text('obj-m += measure.o\nmeasure-y := probe.o native_blob.o\n');command('module-build',['make','-C',ROOT/'kernel','O='+str(NATIVE),'M='+str(mod),'modules','-j2']);packed(out/'measure.ko.gz',(mod/'measure.ko').read_bytes());command('module-disassembly',['objdump','-drw',mod/'measure.o'])
   command('controller-build',['clang++-18','-O2','-std=c++17','-static',*inc,HERE/'control.cpp',CANON/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',w/'control']);packed(out/'control.gz',(w/'control').read_bytes())
   print('Build complete',flush=True);return
  path=HERE / '../../native-abi/percpu-gs-origin/run.py';source=path.read_text().replace('timeout=240','timeout=600').replace('-start<240','-start<600');packed(out/'transport.py.gz',source.encode());spec=importlib.util.spec_from_file_location('transport',path);t=importlib.util.module_from_spec(spec);exec(compile(source,str(path),'exec'),t.__dict__)
  files={'control':w/'control','manifest.csv':w/'manifest.csv','measure.ko':w/'module/measure.ko'}
  for row in csv.DictReader((w/'manifest.csv').open()):files[row['path'].lstrip('/')]=w/row['path'].lstrip('/')
  if a.stage=='compiled':(w/'oracle.csv').write_bytes(gzip.decompress((out/'native/oracle.csv.gz').read_bytes()));files['oracle.csv']=w/'oracle.csv'
  image=NATIVE/'arch/x86/boot/bzImage';packed(out/'context.json.gz',json.dumps(dict(image=str(image),image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source=str(CANON/'linked-ir.bc'),scope='21 selected full bodies and three BTF dispatch call regions; independent native/BPF KVM; ordinary verifier checks and limits')).encode())
  commands=['/bin/busybox mkdir /fixture','/bin/busybox mount -t ramfs ramfs /fixture','/bin/busybox touch /fixture/alpha /fixture/beta /fixture/gamma']
  for key,symbol in [('get_btf','bpf_get_btf_vmlinux'),('name','btf_name_by_offset'),('nr','btf_nr_types'),('core','core_kernel_text'),('symbol_lookup','kallsyms_lookup'),('lookup_name','kallsyms_lookup_name')]:commands.append(key+"_address=$(/bin/busybox awk '$3==\""+symbol+"\"{print \"0x\"$1}' /proc/kallsyms)")
  commands += ['/bin/busybox insmod /measure.ko '+' '.join(key+'_address="$'+key+'_address"' for key in ('get_btf','name','nr','core','symbol_lookup','lookup_name'))+' > /output/module.log 2>&1','echo $? > /output/module.rc','/control '+a.stage+' > /output/control.txt 2> /output/control.log','echo $? > /output/control.rc','/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clocksource']
  # Keep every failed guest under its attempt receipt; successful final data has the stage name.
  label=receipt.name;t.guest(out,w,image,files,'\n'.join(commands),label)
  for name in ('module','control'):
   value=gzip.decompress((out/label/(name+'.rc.gz')).read_bytes()).strip()
   if value!=b'0':raise RuntimeError(label+' '+name+'='+value.decode())
  shutil.copytree(out/label,out/a.stage,dirs_exist_ok=True)
  for name in ('run.py','shape.cpp','control.cpp','probe.c','bench.c','dispatch.bpf.c','abi.h'):packed(out/(name+'.gz'),(HERE/name).read_bytes())
  print(a.stage+' KVM complete',flush=True)
 except BaseException:packed(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
