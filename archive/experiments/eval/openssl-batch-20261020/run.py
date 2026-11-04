#!/usr/bin/env python3
"""Run unchanged OpenSSL through a linked Linux SHA component and native providers."""
import argparse,csv,gzip,importlib.util,io,json,os,shlex,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
ACTIVE_OUT=None
HARNESS=HERE
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members,CANONICAL
sys.path.insert(0,str(HERE.parent))
from compiler_inputs import freeze_compiler

def main():
 global ACTIVE_OUT
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--compiler',type=Path,default=ROOT/'.build/wk-whole-kernel/20261020T070321Z')
 p.add_argument('--kernel-build',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image'))
 p.add_argument('--prior-attempt',type=Path,action='append',default=[]);p.add_argument('--prior-search',type=Path,action='append',default=[])
 p.add_argument('--source-ir',type=Path,help='retained derived source.bc.gz; default re-extracts canonical bodies')
 p.add_argument('--fixture-tools',type=Path,default=ROOT/'results/wk-openssl-batch-20261020-03')
 p.add_argument('--build-only',action='store_true',help='compile the unchanged components and native provider without starting the historical agent episode')
 p.add_argument('--optimize-proposal',action='store_true',help='optimize bodies at O3 while preserving call boundaries; full unrolling limited to known trip counts up to eight')
 a=p.parse_args();started=time.monotonic();out=a.out.resolve();out.mkdir();ACTIVE_OUT=out;w=out/'work';w.mkdir()
 prior=0;prior_rows=[]
 for attempt in a.prior_attempt:
  end=max((entry.stat().st_mtime for entry in attempt.glob('*.log.gz') if entry.name!='failure.log.gz'),default=(attempt/'plan.json.gz').stat().st_mtime)
  measured=attempt/'attempt-clock.json.gz'
  receipt=json.loads(gzip.decompress(measured.read_bytes())) if measured.exists() else None
  elapsed=receipt['host_elapsed_seconds'] if receipt else max(0,end-(attempt/'plan.json.gz').stat().st_mtime)
  prior+=elapsed
  prior_rows.append(dict(raw=str(attempt),seconds=elapsed,scope=('measured failed attempt' if receipt.get('failure') else 'measured earlier completed search run')+', excludes untimed authoring' if receipt else 'filesystem lower bound on failed preparation, excludes untimed authoring'))
 for search in a.prior_search:
  receipts=[]
  for repeat in (1,2):
   with gzip.open(search/f'compiled-{repeat}/decision.csv.gz','rt')as stream:receipts.append(int(next(csv.DictReader(stream))['setup_ns']))
  elapsed=max(receipts)/1e9;prior+=elapsed;prior_rows.append(dict(raw=str(search),seconds=elapsed,scope='maximum independently charged prior search prefix; includes its earlier failed policy; excludes future application jobs'))
 packed(out/'prior-costs.json.gz',json.dumps(prior_rows).encode())
 bound=a.fixture_tools
 plan=dict(scope='unchanged OpenSSL dgst streams arbitrary file lengths through explicit component commands; owned state remains resident',
  repeats=2,blocks=32,priced_bytes=1048576,future_jobs=0 if a.build_only else 20000,build_only=a.build_only,clock='CLOCK_MONOTONIC / bpf_ktime_get_ns, HPET selected after observed TSC changes/skew; zero-call control, no subtraction',
  proposal='version 3 advertises 128-block requests; baseline and unchanged use 16, shared 8192-byte input field and identical export/layout contract',optimize_proposal=a.optimize_proposal,
  keep=None if a.build_only else dict(minimum_gain_percent=5,minimum_wins=24,future_jobs=20000,payback=True),
  selection='no episode or selection in build-only mode'if a.build_only else 'compiled baseline only; each independent repeat charges preparation and its native/compiled evaluation prefix; excludes other repeat future jobs',rollback='original compiled component',native='separate KVM source oracle, not an available fallback',
  historical_source_build_cost='excluded and unamortized')
 packed(out/'plan.json.gz',json.dumps(plan,indent=2).encode())
 for n in ('run.py','component.cpp','control.cpp','api.h','caller.cpp','provider.cpp','report.py','optimize.cpp'):packed(out/(n+'.gz'),(HERE/n).read_bytes())
 snap=w/'snapshot';headers=snap/'archive/experiments/rt-component-runtime/sha-init';headers.mkdir(parents=True)
 for n in ('bound.h','fixture.h','manager.h'):
  data=gzip.decompress((bound/(n+'.gz')).read_bytes());(headers/n).write_bytes(data);packed(out/(n+'.gz'),data)
 runtime=snap/'runtime/link/compiled';runtime.mkdir(parents=True)
 for n in ('load.h','link.h'):
  data=gzip.decompress((bound/(n+'.gz')).read_bytes());(runtime/n).write_bytes(data);packed(out/(n+'.gz'),data)
 names={'manager.o','prepare.so','elf-link','contract','context_object','compiled_imports','export_abi'}
 tools=retained_work_members(bound,names)
 for n,data in tools.items():(w/n).write_bytes(data);(w/n).chmod(0o755)
 a.compiler,context,census=freeze_compiler(a.compiler,w);stages=context['lowering_stages']
 packed(out/'source-context.json.gz',json.dumps(context,indent=2).encode())
 flags=shlex.split(command(out,['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],'llvm-flags').decode())
 command(out,['clang++-18',*flags,'-std=c++17','-O2',HERE/'optimize.cpp','-o',w/'optimize'],'build-proposal-policy')
 includes=['-I',HERE,'-I',HARNESS,'-I',headers,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_STATIC_CALL_BTF=str(CANONICAL/'vmlinux.btf'),EBPFOS_ASM_FILES_FEATURES=str(CANONICAL/'feature-bits.tsv'),P_X86_TABLE=str(CANONICAL/'p-source-table.tsv'))
 for n in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR','EBPFOS_NATIVE_REGISTRY'):env.pop(n,None)
 def lower(name,current,exports):
  target=w/(name+'-context.bc');command(out,[w/'context_object',current,target,*exports],name+'-context');current=target
  for stage,plugins,passes in stages:
   target=w/(name+'-'+stage+'.bc')
   command(out,['opt-18',*['-load-pass-plugin='+str(a.compiler/(n+'.so')) for n in plugins],'-passes='+passes,current,'-o',target],name+'-'+stage,env=env);current=target
  normalized=w/(name+'-sections.bc');command(out,[w/'context_object',current,normalized,*exports],name+'-sections');current=normalized
  target=w/(name+'-prepared.bc')
  command(out,['opt-18','-mtriple=bpf','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',current,'-o',target],name+'-prepare')
  command(out,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',w/(name+'.o')],name+'-emit')
  packed(out/(name+'.o.gz'),(w/(name+'.o')).read_bytes())
  command(out,['llvm-objdump-18','-dr',w/(name+'.o')],name+'-disassembly')
 common=['clang++-18','-std=c++17','-fno-exceptions','-fno-rtti','-target','x86_64-unknown-linux-gnu','-O2','-g','-fshort-wchar','-funsigned-char','-fno-vectorize','-fno-slp-vectorize',*includes]
 if a.source_ir:
  (w/'source.bc').write_bytes(gzip.decompress(a.source_ir.read_bytes()))
 else:
  command(out,[a.compiler/'units','--input',CANONICAL/'linked-ir.bc','--out',w/'selected','--select-function=sha256_init,sha224_init,sha256_blocks_generic'],'extract-source')
  command(out,['llvm-link-18',*sorted((w/'selected').glob('*.bc')),'-o',w/'selected.bc'],'group-source')
  command(out,[w/'export_abi',w/'selected.bc',w/'source.bc'],'source-abi')
 packed(out/'source.bc.gz',(w/'source.bc').read_bytes())
 for name,extra in [('base',[]),('unchanged',['-DWK_VARIANT=2','-DWK_EXTENSION']),('proposal',['-DWK_VARIANT=3','-DWK_BATCHED=1','-DWK_EXTENSION'])]:
  command(out,[*common,*extra,'-emit-llvm','-c',HERE/'component.cpp','-o',w/(name+'-wrapper.bc')],name+'-source')
  command(out,[w/'compiled_imports',w/(name+'-wrapper.bc'),w/(name+'-bound.bc'),w/'source.bc'],name+'-imports')
  command(out,['llvm-link-18',w/(name+'-bound.bc'),w/'source.bc','-o',w/(name+'.bc')],name+'-compose')
  current=w/(name+'.bc')
  if name=='proposal' and a.optimize_proposal:
   command(out,[w/'optimize',current,w/'proposal-inline.bc','rt_sha_apply'],'inline-proposal')
   current=w/'proposal-O3.bc';command(out,['opt-18','-passes=default<O3>','-unroll-threshold=7000','-unroll-full-max-count=8','-unroll-allow-partial=false','-unroll-runtime=false',w/'proposal-inline.bc','-o',current],'optimize-proposal')
  lower(name,current,['rt_sha_apply','wk_sha_owned','wk_sha_license'])
 (w/'base-provider.o').write_bytes((w/'base.o').read_bytes())
 command(out,[*common,'-emit-llvm','-c',HERE/'caller.cpp','-o',w/'caller.bc'],'caller-source')
 command(out,[w/'compiled_imports',w/'caller.bc',w/'caller-bound.bc',w/'base.bc'],'caller-imports')
 lower('caller',w/'caller-bound.bc',['wk_sha_entry'])
 command(out,[w/'elf-link',w/'base.o',w/'base-provider.o',w/'caller.o'],'link-caller')
 for name,contract in [('base','required'),('proposal','candidate')]:
  command(out,[w/'contract',w/(name+'.o'),'rt_sha_apply',w/(contract+'.bin'),w/(name+'-contract.json'),'--storage-type','wk_sha_owner'],name+'-contract')
  packed(out/(contract+'.bin.gz'),(w/(contract+'.bin')).read_bytes())
 if (w/'required.bin').read_bytes()!=(w/'candidate.bin').read_bytes():raise RuntimeError('proposal changes export/layout contract')
 command(out,[w/'optimize',w/'source.bc',w/'native-clean.bc','native-no-fentry'],'native-no-fentry')
 command(out,['clang-18','-O2','-fPIC','-c',w/'native-clean.bc','-o',w/'native-source.o'],'native-linux')
 native_relocations=command(out,['llvm-readelf-18','--relocs',w/'native-source.o'],'native-relocations')
 if b'__fentry__' in native_relocations:raise RuntimeError('native oracle still contains profiling entry calls')
 packed(out/'native-no-fentry.json.gz',json.dumps(dict(fentry_relocations=0,scope='removed inherited native fentry-call attribute; source IR instructions unchanged')).encode())
 command(out,['clang++-18','-std=c++17','-O2','-fPIC','-shared',*includes,HERE/'provider.cpp',w/'native-source.o','-Wl,-Bsymbolic','-lcrypto','-l:libbpf.so.1','-o',w/'wksha.so'],'OpenSSL-provider')
 library=a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',library,'-lelf','-lz','-lzstd','-o',w/'control'],'controller')
 path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('wk_sha_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 packed(out/'transport.py.gz',path.read_bytes())
 packed(out/'build-cost.json.gz',json.dumps(dict(host_build_seconds=time.monotonic()-started,scope='current preparation; historical construction excluded')).encode())
 files={n:w/n for n in ('control','base.o','manager.o','unchanged.o','proposal.o','required.bin','candidate.bin','wksha.so')}
 for name,path in [('openssl','/usr/bin/openssl'),('ld.so','/lib64/ld-linux-x86-64.so.2')]+[(n,'/lib/x86_64-linux-gnu/'+n) for n in ['libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1']]:files[name]=Path(path).resolve()
 for size in [0,1,55,56,63,64,65,1024,4096,65536,1048576]:
  path=w/('input-'+str(size));pattern=bytes((i*29+7)&255 for i in range(256));path.write_bytes((pattern*((size+255)//256))[:size]);files[path.name]=path

 if a.build_only:
  packed(out/'build-only.json.gz',json.dumps(dict(KVM_boots=0,scope='full existing compiler pipeline, original Linux SHA bodies, native provider and unchanged public component contracts; no agent episode executed')).encode())
  return

 preparation=time.monotonic()-started
 for repeat in (1,2):
  repeat_started=time.monotonic()
  for mode in ('native','compiled'):
   label=f'{mode}-{repeat}';cost=int((prior+preparation+time.monotonic()-repeat_started)*1e9)
   selected=dict(files)
   if mode=='compiled':
    with gzip.open(out/f'native-{repeat}/jobs.csv.gz','rt') as f:rows=list(csv.DictReader(f))
    best={}
    for row in rows:
     if int(row['size'])==1048576 and int(row['block'])<32 and row['phase'] in ('base','builtin'):
      key=int(row['block']);best[key]=min(best.get(key,10**30),int(row['job_ns']))
    costs=w/f'native-costs-{repeat}.csv'
    with costs.open('w',newline='') as f:
     writer=csv.writer(f,lineterminator='\n');writer.writerow(['block','job_ns']);writer.writerows(sorted(best.items()))
    selected['native-costs.csv']=costs
   transport.guest(out,w,a.kernel_build/'arch/x86/boot/bzImage',selected,f'/control {mode} {repeat} {cost} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=900)
   rc=gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()
   if rc!=b'0':raise RuntimeError(label+' control failed: '+rc.decode())
   print(label+' complete',flush=True)
 packed(out/'study-cost.json.gz',json.dumps(dict(host_elapsed_seconds=time.monotonic()-started,scope='current build, all four guest transports; overlaps charged prefix')).encode())
 with tarfile.open(out/'work.tar.gz','w:gz') as archive:
  for entry in w.iterdir():
   if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
 print('four separate-native/compiled KVM boots complete',flush=True)
 spec=importlib.util.spec_from_file_location('wk_openssl_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(out,a.prior_attempt,a.prior_search)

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
