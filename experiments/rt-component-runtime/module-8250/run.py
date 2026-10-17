#!/usr/bin/env python3
"""Prepare the 8250 entry graph and exercise unpublished candidate rollback."""
import argparse,atexit,csv,gzip,hashlib,importlib.util,json,os,shlex,subprocess,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
from run_minmax import command,packed,restore_compiler,retained_work_members
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--work',type=Path,required=True)
 p.add_argument('--kernel-build',type=Path,default=ROOT/'.build/rt-native-entry-20261014-01/image-final');a=p.parse_args()
 out=a.out.resolve();work=a.work.resolve();out.mkdir(exist_ok=True);work.mkdir(exist_ok=True)
 snapshot=json.loads((ROOT/'.build/wk-whole-kernel/module-cut-current.json').read_text())
 members=[r['function'] for r in csv.DictReader(open(ROOT/'experiments/wk-module-cut/members.csv')) if r['module']=='drivers/tty/serial/8250']
 (work/'members.txt').write_text('\n'.join(members)+'\n');assert len(members)==129
 # Snapshot only the small current verdict table. Pending is not admission.
 raw=Path(snapshot['raw'])/'8250/per-function.jsonl.gz'
 packed(out/'wk-verdicts.jsonl.gz',gzip.decompress(raw.read_bytes()))
 flags=command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','analysis','irreader','support'],'llvm-flags').decode()
 library='/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'
 includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
 command(out,['clang++-18',*shlex.split(flags),'-std=c++17','-O2',*includes,ROOT/'tools/componentizer/component_link/entry_plan.cpp',library,'-lelf','-lz','-lzstd','-o',work/'entry-plan'],'entry-plan-build')
 native_units=[Path('/var/tmp/sc-native-inline-cr4-20261012/image/drivers/tty/serial/8250')/('8250_'+name+'.o') for name in ['core','port','early','platform','pnp']]
 command(out,['llvm-link-18',*native_units,'-o',work/'original-module.bc'],'original-module-link')
 packed(out/'original-module.bc.gz',(work/'original-module.bc').read_bytes())
 plan_args=list(map(str,[work/'entry-plan',work/'original-module.bc',a.kernel_build/'vmlinux',work/'members.txt']))
 # The module census and runtime build are independent. Retain direct output
 # files so even an interrupted controller leaves its diagnostic output.
 plan_output=(work/'entry-plan.jsonl').open('wb');plan_errors=(work/'entry-plan.stderr').open('wb')
 plan_process=subprocess.Popen(['timeout','--kill-after=5s','300s',*plan_args],stdout=plan_output,stderr=plan_errors)
 def stop_plan():
  if plan_process.poll() is None:plan_process.terminate();plan_process.wait(timeout=10)
 atexit.register(stop_plan)
 record=restore_compiler(ROOT/'results/rt-busybox-random-link-20261015-02',work/'compiler',namespace='runtime-compiler')
 packed(out/'runtime-compiler-record.json.gz',json.dumps(record,indent=2).encode())
 prepare=retained_work_members(ROOT/'results/rt-fileref-layout-20261014-03',('prepare.so',))['prepare.so'];(work/'prepare.so').write_bytes(prepare)
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_STATIC_CALL_BTF=str(a.kernel_build/'vmlinux'),EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
 common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fno-vectorize','-fno-slp-vectorize','-fno-eliminate-unused-debug-types','-DEBPFOS_PROGRAM_BATCH_CAPACITY=129',*includes,'-I',HERE]
 sources=[ROOT/'runtime/compiled/load.c',ROOT/'runtime/compiled/program_batch.c',HERE/'manager.c'];units=[];native=[]
 for source in sources:
  unit=work/(source.stem+'.bc');command(out,[*common,'-emit-llvm','-c',source,'-o',unit],source.stem+'-source');units.append(unit)
  obj=work/(source.stem+'-native.o');command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-c',source,'-o',obj],source.stem+'-native');native.append(obj)
 command(out,['llvm-link-18',*units,'-o',work/'manager-input.bc'],'manager-link');current=work/'manager-input.bc'
 for stage,plugins,passes in record['lowering_stages']:
  target=work/('manager-'+stage+'.bc');command(out,['opt-18',*['-load-pass-plugin='+str(work/'compiler'/(name+'.so')) for name in plugins],'-passes='+passes,current,'-o',target],'manager-'+stage,env=env);current=target
 command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(work/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',work/'manager-final.bc'],'manager-prepare')
 command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'manager-final.bc','-o',work/'manager.o'],'manager-emit')
 command(out,['clang++-18','-O2','-static','-std=c++17',*includes,HERE/'control.cpp',*native,library,'-lelf','-lz','-lzstd','-o',work/'control'],'control-build')
 script='''#!/bin/busybox sh
set -e
i=0
while [ "$i" -lt 128 ]; do
 printf 'RT8250 tty %03d\\n' "$i" > /dev/ttyS0
 /control drain
 printf '<0>RT8250 printk %03d\\n' "$i" > /dev/kmsg
 printf '%03d\\n' "$i" >> /output/console-completed
 /bin/busybox sleep 0.01
 i=$((i+1))
done
''';(work/'console-workload').write_text(script);packed(out/'workload.gz',script.encode())
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py');transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 image=a.kernel_build/'arch/x86/boot/bzImage'
 packed(out/'context.json.gz',json.dumps(dict(wk=snapshot,original_units=list(map(str,native_units)),runtime_image=str(image),runtime_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),scope='unpublished load-only controls, no driver replacement'),indent=2).encode())
 for mode in ['native','compiled']:
  transport.guest(out,work,image,{name:work/name for name in ['control','manager.o','console-workload']},'/control '+mode+' > /output/control.stdout 2> /output/control.log\necho $? > /output/control.rc\n',mode)
  assert gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip()==b'0',mode
  print(mode+' KVM complete',flush=True)
 assert gzip.decompress((out/'native/checks.csv.gz').read_bytes())==gzip.decompress((out/'compiled/checks.csv.gz').read_bytes())
 assert gzip.decompress((out/'native/console-completed.gz').read_bytes())==gzip.decompress((out/'compiled/console-completed.gz').read_bytes())
 for mode in ['native','compiled']:
  serial=gzip.decompress((out/(mode+'-serial.log.gz')).read_bytes()).replace(b'\r',b'')
  for channel in ['tty','printk']:
   for i in range(128):assert serial.count(('RT8250 '+channel+f' {i:03d}\n').encode())==1,(mode,channel,i)
 result=plan_process.wait();plan_output.close();plan_errors.close()
 packed(out/'entry-plan.log.gz',json.dumps(dict(argv=plan_args,rc=result)).encode()+b'\n'+(work/'entry-plan.stderr').read_bytes())
 assert result==0,'entry plan'
 packed(out/'entry-plan.jsonl.gz',(work/'entry-plan.jsonl').read_bytes())
 print('Separate native and compiled policy runs agree; 512 console records delivered',flush=True)
if __name__=='__main__':main()
