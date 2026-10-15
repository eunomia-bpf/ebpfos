#!/usr/bin/env python3
"""Extend a verified native registry with original live APIs for module cuts."""
import csv,gzip,hashlib,json,os,re,shlex,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from kvm_guest import GuestProcess

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def packed(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_bytes(gzip.compress(data if isinstance(data,bytes) else json.dumps(data).encode(),mtime=0))
def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/scheduler-cut-current.json').read_text());work=Path(state['build']);raw=Path(state['raw']);old=ROOT/'.build/wk-whole-kernel/wk-module-cut-20261015T044116Z';oldraw=ROOT/'results/wk-module-cut-20261015T044116Z';commands=[]
 def command(label,argv):
  argv=list(map(str,argv));p=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=1800);packed(raw/(label+'.log.gz'),p.stdout);commands.append(dict(label=label,argv=argv,rc=p.returncode));packed(raw/'image-commands.json.gz',commands)
  if p.returncode:raise RuntimeError(label+': '+p.stdout[-1500:].decode(errors='replace'))
  return p.stdout
 capture=(old/'native-capture.def').read_text();existing=[line for line in capture.splitlines() if line.startswith('NATIVE_FUNCTION(_find_next_bit,')];assert len(existing)==1
 base=(old/'module-native.def').read_text()+'\n/* Existing flags from verified image capture. */\n'+existing[0]+'\n';(work/'compiler-base.def').write_text(base)
 argv=[old/'register-boundary',work/'outside-missing.csv',work/'compiler-base.def',old/'image/vmlinux',old/'image/vmlinux',work/'module-native.def']
 result=command('native-selection',argv);packed(raw/'native-boundary.json.gz',json.loads(result));metadata=json.loads(result)
 extra=(work/'module-native.def').read_text()[len(base):];(work/'registration-extension.def').write_text(extra)
 selected={r['native_symbol'] for r in metadata['entries'] if r['status']=='selected'}
 (work/'native-capture.def').write_text(capture+'\n'+extra)
 packed(raw/'compiler-native.def.gz',(work/'module-native.def').read_bytes());packed(raw/'registration-extension.def.gz',extra.encode());packed(raw/'native-capture.def.gz',(work/'native-capture.def').read_bytes())
 symbols=command('machine-symbols',['llvm-nm-18','--defined-only',old/'image/vmlinux.o']).decode();local={line.split()[-1] for line in symbols.splitlines() if len(line.split())>=3 and line.split()[-2]=='t'};globalize=sorted(local&selected);(work/'globalize.names').write_text('\n'.join(globalize)+'\n')
 command('globalize-original-symbols',['llvm-objcopy-18','--globalize-symbols='+str(work/'globalize.names'),old/'image/vmlinux.o',work/'machine-base.o'])
 command('machine-archive',['llvm-ar-18','cDPrST',work/'machine-base.a',work/'machine-base.o'])
 partial=work/'partial-list/linux';partial.mkdir(parents=True,exist_ok=True);(partial/'ebpfos_native_set.def').write_text(extra)
 previous=read(oldraw/'image-commands.json.gz');registration=next(x['argv'] for x in previous if x['label']=='registration-object')
 registration=[arg.replace(str(old),str(work)).replace('wk_module_cut_extension','wk_scheduler_cut_extension') for arg in registration]
 command('registration-object',registration)
 image_argv=read(oldraw/'image-command.json.gz')['argv'];image_argv=[arg.replace(str(old),str(work)).replace(str(oldraw),str(raw)) for arg in image_argv]
 packed(raw/'image-command.json.gz',dict(argv=image_argv,additional_original_apis=len(selected),globalized_symbols=globalize,canonical_inputs_copied=0,kernel_semantics_changes=0))
 command('image',image_argv)
 source=ROOT/'experiments/wk-busybox-open/definition_json.cpp';flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','support'],text=True))
 command('definition-json-build',['clang++-18','-O2',*flags,'-std=c++17','-DNATIVE_DEFINITION="'+str(work/'module-native.def')+'"',source,'-o',work/'definition-json'])
 parsed=command('definition-json',[work/'definition-json']);packed(raw/'candidate-definition.json.gz',json.loads(parsed))
 image=work/'image';kernel=image/'arch/x86/boot/bzImage';argv=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m','4096','-kernel',str(kernel),'-initrd',str(old/'registry-guest/initramfs.gz'),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']
 started=time.monotonic();log=work/'registry.serial.log'
 with log.open('wb') as stream:
  guest=GuestProcess(argv,timeout=180,stdout=stream,stderr=subprocess.STDOUT)
  while guest.poll() is None and time.monotonic()-started<170:
   if b'MODULE_REGISTRY_COMPLETE' in log.read_bytes():guest.shutdown(grace=5);break
   time.sleep(1)
  rc=guest.shutdown(grace=5)
 text=log.read_bytes();packed(raw/'registry.serial.log.gz',text)
 groups=[dict(count=int(n),registration=int(rc)) for n,rc in re.findall(rb'native kfunc set: count=(\d+) registration=(-?\d+)',text)]
 result=dict(argv=argv,rc=rc,complete=b'MODULE_REGISTRY_COMPLETE' in text,seconds=time.monotonic()-started,groups=groups,ids=sum(x['count'] for x in groups),image_sha256=hashlib.sha256(kernel.read_bytes()).hexdigest(),compiler_calls=0,bpf_loads=0)
 packed(raw/'registry.json.gz',result)
 if not result['complete'] or not groups or any(g['registration'] for g in groups):raise RuntimeError('registry bootstrap incomplete: inspect compressed serial')
 state.update(image=str(image),definition=str(work/'module-native.def'),image_sha256=result['image_sha256'],registered_ids=result['ids'],additional=len(selected),unavailable=metadata['failed']);(ROOT/'.build/wk-whole-kernel/scheduler-cut-current.json').write_text(json.dumps(state,indent=2)+'\n')
 print('native registry verified',result['ids'],'additional',len(selected),'unavailable',metadata['failed'],flush=True)
if __name__=='__main__':main()
