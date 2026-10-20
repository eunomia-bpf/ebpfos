#!/usr/bin/env python3
"""Measure complete one-block hashing through a linked BPF component."""
import argparse,csv,gzip,importlib.util,io,json,os,shlex,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
ACTIVE_OUT=None
HARNESS=HERE.parent/'hook-free-sha-20261020'
sys.path.insert(0,str(ROOT/'experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members,CANONICAL

def main():
 global ACTIVE_OUT
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/wk-open-image-20261019T194106Z')
 p.add_argument('--kernel-build',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image'))
 p.add_argument('--prior-attempt',type=Path,action='append',default=[])
 p.add_argument('--source-ir',type=Path,help='retained derived source.bc.gz; default re-extracts canonical bodies')
 a=p.parse_args();started=time.monotonic();out=a.out.resolve();out.mkdir();ACTIVE_OUT=out;w=out/'work';w.mkdir()
 prior=0;prior_rows=[]
 for attempt in a.prior_attempt:
  end=max((entry.stat().st_mtime for entry in attempt.glob('*.log.gz') if entry.name!='failure.log.gz'),default=(attempt/'plan.json.gz').stat().st_mtime)
  measured=attempt/'attempt-clock.json.gz'
  receipt=json.loads(gzip.decompress(measured.read_bytes())) if measured.exists() else None
  elapsed=receipt['host_elapsed_seconds'] if receipt else max(0,end-(attempt/'plan.json.gz').stat().st_mtime)
  prior+=elapsed
  prior_rows.append(dict(raw=str(attempt),seconds=elapsed,scope=('measured failed attempt' if receipt.get('failure') else 'measured earlier completed search run')+', excludes untimed authoring' if receipt else 'filesystem lower bound on failed preparation, excludes untimed authoring'))
 packed(out/'prior-costs.json.gz',json.dumps(prior_rows).encode())
 bound=ROOT/'results/rt-sha-bound-20261020-03';source=ROOT/'results/rt-sha-init-20261020-03'
 plan=dict(scope='55-byte-message SHA-224/256 batch workload, original Linux initializers and compressor; not a packaged application',
  repeats=2,blocks=32,algorithms=[0,1],counts=[0,64,256],clock='CLOCK_MONOTONIC / bpf_ktime_get_ns, HPET selected after observed TSC changes/skew; zero-call control, no subtraction',
  proposal='ordinary LLVM inlining of component-internal leaves including inline-assembly bodies; caller remains separate',
  keep=dict(minimum_gain_percent=5,minimum_wins=24,future_jobs=1000,payback=True),
  rollback='original compiled component',native='separate KVM source oracle',
  historical_source_build_cost='excluded and unamortized')
 packed(out/'plan.json.gz',json.dumps(plan,indent=2).encode())
 for n in ('run.py','component.c','control.cpp','reference.h','inline_leaves.cpp'):packed(out/(n+'.gz'),(HERE/n).read_bytes())
 for n in ('batch.c','batch.h'):packed(out/(n+'.gz'),(HARNESS/n).read_bytes())
 snap=w/'snapshot';headers=snap/'experiments/rt-component-runtime/sha-init';headers.mkdir(parents=True)
 for n in ('bound.h','fixture.h','manager.h'):
  data=gzip.decompress((bound/(n+'.gz')).read_bytes());(headers/n).write_bytes(data);packed(out/(n+'.gz'),data)
 runtime=snap/'runtime/compiled';runtime.mkdir(parents=True)
 for n in ('load.h','link.h'):
  data=gzip.decompress((bound/(n+'.gz')).read_bytes());(runtime/n).write_bytes(data);packed(out/(n+'.gz'),data)
 names={'manager.o','prepare.so','elf-link','contract'}
 tools=retained_work_members(bound,names)
 for n,data in tools.items():(w/n).write_bytes(data);(w/n).chmod(0o755)
 for n in ('context_object','compiled_imports','export_abi'):
  (w/n).write_bytes((source/'work'/n).read_bytes());(w/n).chmod(0o755)
 context=json.loads(gzip.decompress((source/'context.json.gz').read_bytes()));stages=context['stages']
 packed(out/'source-context.json.gz',json.dumps(context,indent=2).encode())
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],'llvm-flags').decode())
 includes=['-I',HERE,'-I',HARNESS,'-I',headers,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
 command(out,['clang++-18',*flags,'-std=c++17','-O2',HERE/'inline_leaves.cpp','-o',w/'inline-leaves'],'build-proposal-tool')
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 for n in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR','EBPFOS_NATIVE_REGISTRY'):env.pop(n,None)
 def lower(name,current,exports):
  target=w/(name+'-context.bc');command(out,[w/'context_object',current,target,*exports],name+'-context');current=target
  for stage,plugins,passes in stages:
   target=w/(name+'-'+stage+'.bc')
   command(out,['opt-18',*['-load-pass-plugin='+str(a.compiler/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
  target=w/(name+'-prepared.bc')
  command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',w/(name+'.o')],name+'-emit')
  packed(out/(name+'.o.gz'),(w/(name+'.o')).read_bytes())
  command(out,['llvm-objdump-18','-dr',w/(name+'.o')],name+'-disassembly')
 common=['clang-18','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize',*includes]
 if a.source_ir:
  (w/'source.bc').write_bytes(gzip.decompress(a.source_ir.read_bytes()))
 else:
  command(out,[a.compiler/'units','--input',CANONICAL/'linked-ir.bc','--out',w/'selected','--select-function=sha256_init,sha224_init,sha256_blocks_generic'],'extract-source')
  command(out,['llvm-link-18',*sorted((w/'selected').glob('*.bc')),'-o',w/'selected.bc'],'group-source')
  command(out,[w/'export_abi',w/'selected.bc',w/'source.bc'],'source-abi')
 packed(out/'source.bc.gz',(w/'source.bc').read_bytes())
 for name,extra in [('base',[]),('provider',['-DRT_SHA_VARIANT=2','-DRT_SHA_EXTENSION'])]:
  command(out,[*common,*extra,'-emit-llvm','-c',HERE/'component.c','-o',w/(name+'-wrapper.bc')],name+'-source')
  command(out,[w/'compiled_imports',w/(name+'-wrapper.bc'),w/(name+'-bound.bc'),w/'source.bc'],name+'-imports')
  command(out,['llvm-link-18',w/(name+'-bound.bc'),w/'source.bc','-o',w/(name+'.bc')],name+'-compose')
  lower(name,w/(name+'.bc'),['rt_sha_apply','rt_sha_owned','rt_sha_license'])
 (w/'base-provider.o').write_bytes((w/'base.o').read_bytes())
 command(out,[w/'inline-leaves',w/'provider.bc',w/'proposal.bc','rt_sha_apply'],'agent-proposal')
 command(out,[*common,'-emit-llvm','-c',HARNESS/'batch.c','-o',w/'caller.bc'],'caller-source')
 command(out,[w/'compiled_imports',w/'caller.bc',w/'caller-bound.bc',w/'base.bc'],'caller-imports')
 lower('caller',w/'caller-bound.bc',['wk_sha_batch_entry'])
 command(out,[w/'elf-link',w/'base.o',w/'base-provider.o',w/'caller.o'],'link-caller')
 lower('proposal',w/'proposal.bc',['rt_sha_apply','rt_sha_owned','rt_sha_license'])
 (w/'unchanged.o').write_bytes((w/'provider.o').read_bytes())
 for name,contract in [('base','required'),('proposal','candidate')]:
  command(out,[w/'contract',w/(name+'.o'),'rt_sha_apply',w/(contract+'.bin'),w/(name+'-contract.json'),'--storage-type','rt_sha_state'],name+'-contract')
  packed(out/(contract+'.bin.gz'),(w/(contract+'.bin')).read_bytes())
 if (w/'required.bin').read_bytes()!=(w/'candidate.bin').read_bytes():raise RuntimeError('proposal changes export/layout contract')
 command(out,['clang-18','-O2','-c',w/'source.bc','-o',w/'native-source.o'],'native-linux')
 command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_sha_apply=native_sha_apply1','-Drt_sha_owned=native_sha_owned','-c',HERE/'component.c','-o',w/'native1.o'],'native-component')
 command(out,[*common,'-DEBPFOS_LOAD_NATIVE_ORACLE','-Drt_sha_apply=native_sha_apply1','-Dwk_sha_batch_entry=native_sha_batch_entry','-c',HARNESS/'batch.c','-o',w/'native-caller.o'],'native-caller')
 library=a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',w/'native1.o',w/'native-source.o',w/'native-caller.o',library,'-lelf','-lz','-lzstd','-o',w/'control'],'controller')
 path=ROOT/'experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('wk_sha_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 packed(out/'build-cost.json.gz',json.dumps(dict(host_build_seconds=time.monotonic()-started,scope='current preparation; historical construction excluded')).encode())
 files={n:w/n for n in ('control','base.o','manager.o','unchanged.o','proposal.o','required.bin','candidate.bin')}
 for repeat in (1,2):
  for mode in ('native','compiled'):
   label=f'{mode}-{repeat}';cost=int((prior+time.monotonic()-started)*1e9)
   selected=dict(files)
   if mode=='compiled':
    with gzip.open(out/f'native-{repeat}/cases.csv.gz','rt') as f:rows=list(csv.DictReader(f))
    costs=w/f'native-costs-{repeat}.csv'
    with costs.open('w',newline='') as f:
     writer=csv.writer(f,lineterminator='\n');writer.writerow(['block','algorithm','count','job_ns'])
     for row in rows:
      if row['phase']=='base' and int(row['count']):writer.writerow([row[n] for n in ('block','algorithm','count','job_ns')])
    selected['native-costs.csv']=costs
   transport.guest(out,w,a.kernel_build/'arch/x86/boot/bzImage',selected,f'/control {mode} {repeat} {cost} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label)
   rc=gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()
   if rc!=b'0':raise RuntimeError(label+' control failed: '+rc.decode())
   print(label+' complete',flush=True)
 packed(out/'study-cost.json.gz',json.dumps(dict(host_elapsed_seconds=time.monotonic()-started,scope='current build, all four guest transports; overlaps charged prefix')).encode())
 with tarfile.open(out/'work.tar.gz','w:gz') as archive:
  for entry in w.iterdir():
   if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
 print('four separate-native/compiled KVM boots complete',flush=True)
 from report import report
 report(out)

if __name__=='__main__':
 start=time.monotonic()
 try:main()
 finally:
  if ACTIVE_OUT:
   packed(ACTIVE_OUT/'attempt-clock.json.gz',json.dumps(dict(host_elapsed_seconds=time.monotonic()-start,failure=sys.exc_info()[0].__name__ if sys.exc_info()[0] else None)).encode())
   if not(ACTIVE_OUT/'work.tar.gz').exists():
    with tarfile.open(ACTIVE_OUT/'work.tar.gz','w:gz') as archive:
     for entry in (ACTIVE_OUT/'work').iterdir():
      if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
