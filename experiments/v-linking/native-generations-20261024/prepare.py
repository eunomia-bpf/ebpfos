#!/usr/bin/env python3
"""Build a frozen RT kernel, ORC metadata, and ordinary native version modules."""
import argparse, gzip, json, os, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'native-transactions-20261024'
def main():
 p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--count',type=int,default=1024);p.add_argument('--generations',type=int,default=8);p.add_argument('--resume',action='store_true');a=p.parse_args()
 w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
 def run(label,args,**kw):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,**kw)
  (r/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  print(label,q.returncode,flush=True);q.check_returncode();return q.stdout
 source=w/'source';build=w/'build';build.mkdir(exist_ok=True)
 if not a.resume:
  source.mkdir();pin=run('kernel-pin',['git','-C',ROOT/'kernel','rev-parse','HEAD']).decode().strip()
  with subprocess.Popen(['git','-C',str(ROOT/'kernel'),'archive',pin],stdout=subprocess.PIPE) as ar:
   subprocess.run(['tar','-x','-C',str(source)],stdin=ar.stdout,check=True);ar.stdout.close();assert ar.wait()==0
  (r/'kernel-base.txt').write_text(pin+'\n')
 for path in ['kernel/ebpfos/function_entries.c','kernel/ebpfos/function_entry_slots.h','include/uapi/linux/ebpfos.h']:
  content=(ROOT/'kernel'/path).read_bytes();(source/path).write_bytes(content)
  (r/(path.replace('/','-')+'.gz')).write_bytes(gzip.compress(content))
 run('fixture-generate',['python3',ROOT/'tests/native-source/journal_fixture.py','--count',a.count,'--out',w/'fixture'])
 (source/'kernel/ebpfos/rt_native_fixture.c').write_bytes((w/'fixture/fixture.c').read_bytes())
 makefile=source/'kernel/ebpfos/Makefile';text=makefile.read_text();addition='\nobj-y += rt_native_fixture.o\nCFLAGS_rt_native_fixture.o += -fcf-protection=branch\n'
 if addition not in text:makefile.write_text(text+addition)
 (source/'include/linux/ebpfos_native_set.def').write_text('/* Native module linking test: no BPF imports. */\n')
 config=(ROOT/'experiments/rt-linking/object-bindings-20261024/min.config').read_text()
 config+='\nCONFIG_UNWINDER_FRAME_POINTER=n\nCONFIG_FRAME_POINTER=n\nCONFIG_UNWINDER_ORC=y\nCONFIG_MODULES=y\nCONFIG_MODULE_UNLOAD=y\nCONFIG_DEBUG_INFO_BTF_MODULES=y\nCONFIG_TASKS_RCU=y\nCONFIG_KALLSYMS_ALL=y\nCONFIG_KPROBE_EVENTS=y\nCONFIG_BPF_EVENTS=y\n'
 (w/'min.config').write_text(config);(r/'min.config').write_text(config)
 env=dict(os.environ,KCONFIG_ALLCONFIG=str(w/'min.config'))
 make=['make','-s','-C',source,'O='+str(build),'LLVM=-18','PAHOLE=/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole']
 run('configure',make+['allnoconfig'],env=env)
 run('kernel-build',make+['-j4','bzImage','modules'])
 modules=w/'modules';modules.mkdir(exist_ok=True)
 for generation in range(a.generations):
  name='rt_version_'+str(generation+3)
  code=['#include <linux/module.h>','#include <linux/delay.h>',
   'static unsigned int hold_ms=2000; module_param(hold_ms,uint,0600);',
   'static unsigned int entered; module_param(entered,uint,0400);']
  for i in range(a.count):
   symbol='rt_module_function_'+str(i)
   hold='if(x==~0UL){WRITE_ONCE(entered,1);msleep(READ_ONCE(hold_ms));return '+str(0xabc001+generation+3)+';}' if i==0 else ''
   code+=['unsigned long '+symbol+'(unsigned long);',
    '__attribute__((__noinline__,__no_instrument_function__)) unsigned long '+symbol+'(unsigned long x){'+hold+'return x+'+str(30000+10000*(generation+3)+i)+';}']
  code+=['static unsigned long (*const exports[])(unsigned long) __used = {'+','.join('rt_module_function_'+str(i) for i in range(a.count))+'};',
   'static int __init start(void){return 0;}','static void __exit finish(void){}',
   'module_init(start);module_exit(finish);MODULE_LICENSE("GPL");']
  (modules/(name+'.c')).write_text('\n'.join(code)+'\n')
 (modules/'Makefile').write_text('obj-m += '+' '.join('rt_version_'+str(g+3)+'.o' for g in range(a.generations))+'\n')
 # External modpost objects survived a config change with shifted module
 # fields but unchanged sizeof(struct module). Rebuild the owned module cut.
 run('module-clean',make+['M='+str(modules),'clean'])
 run('module-build',make+['-j4','M='+str(modules),'modules'])
 (r/'kernel.config.gz').write_bytes(gzip.compress((build/'.config').read_bytes()))
 print(build/'arch/x86/boot/bzImage',flush=True)
if __name__=='__main__':main()
