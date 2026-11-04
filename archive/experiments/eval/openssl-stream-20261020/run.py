#!/usr/bin/env python3
"""Price balanced 64 MiB OpenSSL jobs using retained, hook-free linked components."""
import argparse,csv,gzip,importlib.util,json,sys,tarfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,packed,retained_work_members
ACTIVE=None
def main():
 global ACTIVE
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
 p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-openssl-batch-20261020-03')
 p.add_argument('--candidate-run',type=Path,help='use this already compiled, contract-checked proposal with the original retained controls')
 p.add_argument('--protocol',choices=['stream','size-curve','paired','charged','default-future'],default='stream');p.add_argument('--report-dir',type=Path)
 p.add_argument('--search-cost',type=Path,help='compressed JSON with measured additional search-prefix ns')
 p.add_argument('--kernel-build',type=Path,default=Path('/workspaces/canonical/wk-live-20261017/runtime358/image'))
 a=p.parse_args();started=time.monotonic();out=a.out.resolve();out.mkdir();ACTIVE=out;w=out/'work';w.mkdir()
 source=a.source_run.resolve();study=HERE if a.protocol=='stream'else HERE.parent/({'charged':'agent-sha-cost-20261020','default-future':'agent-native-future-20261020','paired':'openssl-paired-20261020'}.get(a.protocol,'openssl-size-curve-20261020'))
 reader_name='episode_report.py'if a.protocol=='charged'else 'report.py'
 for name in ('run.py','control.cpp','report.py'):packed(out/(name+'.gz'),((study/reader_name)if name=='report.py'else (study if name=='control.cpp'else HERE)/name).read_bytes())
 if a.protocol in ('charged','default-future'):packed(out/'shared-stream-control.cpp.gz',(HERE/'control.cpp').read_bytes())
 packed(out/'plan.json.gz',json.dumps(dict(source_run=str(source),candidate_run=str(a.candidate_run.resolve())if a.candidate_run else None,protocol=a.protocol,bytes=64<<20,priced_sizes=([0,64,4096,65536,1048576,64<<20]if a.protocol=='size-curve'else[64<<20]),blocks=32,repeats=2,future_jobs=1024 if a.protocol=='stream'else 0,
  orders='all six permutations of baseline, unchanged replacement and proposal; reversed in repeat two; native default follows each triplet',
  keep='at least 5 percent and 24/32 paired wins against BOTH original and unchanged replacement, plus 1024-job payback'if a.protocol=='stream'else 'no agent retention decision in overhead protocol',
  costs='prior search prefix plus archive restoration/control build, independent native boot and entire compiled evaluation before decision; excludes historical fixture authoring'if a.protocol=='stream'else 'overhead protocol has no selection fee or retention decision; controller does not consume setup-cost argument',
  scope='unmodified OpenSSL process, hot file, public provider, BPF-to-BPF replacement; retained original and unchanged controls; '+('proposal restored from candidate_run'if a.candidate_run else 'all BPF objects reused unchanged')),indent=2).encode())
 if a.protocol=='paired':
  packed(out/'shared-size-control.cpp.gz',(HERE.parent/'openssl-size-curve-20261020/control.cpp').read_bytes())
  plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));plan.update(blocks=36,priced_sizes=[0,64,4096,65536,1048576,64<<20],KVM_boots=2,orders='six variant permutations exactly balanced; native/BPF order alternates inside each variant pair; default-provider placement alternates before/after triplet; second guest reverses variant order',scope='userspace component fixture: separate native-source and BPF OpenSSL processes interleaved in each guest through public provider; no native kernel hooks or whole-kernel performance claim');packed(out/'plan.json.gz',json.dumps(plan,indent=2).encode())
 if a.protocol in ('charged','default-future'):
  horizon=128 if a.protocol=='charged'else 1024
  plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));plan.update(future_jobs=horizon,priced_sizes=[64<<20],native_default_future=a.protocol=='default-future',keep=f'5 percent and 24/32 wins against BOTH original and unchanged replacement, plus charged {horizon}-job payback',costs='earlier measured search prefix plus additional supplied walltime, restoration/controller build, own native guest and compiled calibration; historical fixture development and money/token fees excluded');
  if a.protocol=='default-future':plan['future_orders']='native source/default order alternates by block and reverses in repeat two; compiled jobs in separate guests; kept proposal/original order alternates'
  packed(out/'plan.json.gz',json.dumps(plan,indent=2).encode())
 names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wksha.so'}
 for name,data in retained_work_members(source,names).items():(w/name).write_bytes(data)
 if a.candidate_run:
  candidate=a.candidate_run.resolve();(w/'proposal.o').write_bytes(gzip.decompress((candidate/'proposal.o.gz').read_bytes()))
  packed(out/'proposal.o.gz',(w/'proposal.o').read_bytes())
 relocations=command(out,['llvm-readelf-18','--relocs',w/'wksha.so'],'provider-relocations')
 if b'__fentry__'in relocations:raise RuntimeError('native provider retains inherited profiling calls')
 for name in ('manager.h','api.h'):(w/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
 # manager.h uses the frozen runtime layout, not whatever another lane is editing.
 for name in ('bound.h','fixture.h','load.h','link.h'):
  (w/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
 # Preserve the include tree used by manager.h and its compiled runtime contracts.
 for directory in [w/'archive/experiments/rt-component-runtime/sha-init',w/'runtime/link/compiled']:directory.mkdir(parents=True)
 for name in ('manager.h','bound.h','fixture.h'):(w/'archive/experiments/rt-component-runtime/sha-init'/name).write_bytes((w/name).read_bytes())
 for name in ('load.h','link.h'):(w/'runtime/link/compiled'/name).write_bytes((w/name).read_bytes())
 includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi']
 command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,study/'control.cpp',a.kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control'],'controller')
 files={name:w/name for name in names};files['control']=w/'control'
 for name,path in [('openssl','/usr/bin/openssl'),('ld.so','/lib64/ld-linux-x86-64.so.2')]+[(name,'/lib/x86_64-linux-gnu/'+name)for name in ['libcrypto.so.3','libssl.so.3','libc.so.6','libm.so.6','libstdc++.so.6','libgcc_s.so.1','libbpf.so.1','libelf.so.1','libz.so.1','libzstd.so.1']]:files[name]=Path(path).resolve()
 pattern=bytes((i*29+7)&255 for i in range(256))
 for size in [0,1,55,56,63,64,65,1024,4096,65536,1048576,64<<20]:
  path=w/('input-'+str(size));path.write_bytes((pattern*((size+255)//256))[:size]);files[path.name]=path
 prior=0 if a.protocol in ('size-curve','paired')else max(int(next(csv.DictReader(gzip.open(source/f'compiled-{repeat}/decision.csv.gz','rt')))['setup_ns'])for repeat in (1,2))
 if a.search_cost:
  extra=json.loads(gzip.decompress(a.search_cost.read_bytes()));prior+=int(extra['ns']);packed(out/'additional-search-cost.json.gz',json.dumps(extra).encode())
 packed(out/'prior-cost.json.gz',json.dumps(dict(ns=prior,raw=str(source),scope='not consumed: overhead protocol has no agent decision'if a.protocol in ('size-curve','paired')else 'maximum independently charged earlier search prefix; excludes its future jobs')).encode())
 path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py'
 spec=importlib.util.spec_from_file_location('wk_stream_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
 packed(out/'transport.py.gz',path.read_bytes());preparation=time.monotonic()-started
 for repeat in (1,2):
  repeat_started=time.monotonic()
  for mode in (('paired',)if a.protocol=='paired'else('native','compiled')):
   label=f'{mode}-{repeat}';cost=prior+int((preparation+time.monotonic()-repeat_started)*1e9)
   transport.guest(out,w,a.kernel_build/'arch/x86/boot/bzImage',files,f'/control {mode} {repeat} {cost} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800 if a.protocol=='default-future'else 900)
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' failed')
   print(label+' complete',flush=True)
 spec=importlib.util.spec_from_file_location('wk_stream_report',study/reader_name);report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report);report.report(out,report_dir=a.report_dir)if a.protocol!='stream'else report.report(out)
if __name__=='__main__':
 started=time.monotonic()
 try:main()
 finally:
  if ACTIVE:
   packed(ACTIVE/'attempt-clock.json.gz',json.dumps(dict(seconds=time.monotonic()-started,failure=sys.exc_info()[0].__name__ if sys.exc_info()[0]else None)).encode())
   with tarfile.open(ACTIVE/'work.tar.gz','w:gz')as archive:
    for entry in (ACTIVE/'work').iterdir():
     if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
