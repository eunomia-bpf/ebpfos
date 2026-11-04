#!/usr/bin/env python3
"""Balance original/proposal/native-source/native-zlib Git jobs in two KVM copies."""
import argparse,gzip,importlib.util,json,shutil,subprocess,sys,tarfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-compiler-refresh-20261020-01/application');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--resident-run',type=Path,default=ROOT/'results/wk-git-crc-resident-20261021-01');p.add_argument('--report-dir',type=Path);p.add_argument('--case',choices=['uniform','source'],default='uniform');a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);source=a.source_run.resolve();fixtures=a.fixtures.resolve();resident=a.resident_run.resolve();started=time.monotonic();state=dict(complete=False,KVM_boots=0,phase='waiting-for-disk');
 resumed=(out/'plan.json.gz').exists()
 if resumed:
  previous=json.loads(gzip.decompress((out/'state.json.gz').read_bytes()))
  if previous['phase']!='waiting-for-disk'or previous['KVM_boots']or(out/'work').exists():raise RuntimeError('resume is limited to preparation before any KVM or work directory')
  old_plan=json.loads(gzip.decompress((out/'plan.json.gz').read_bytes()));source=Path(old_plan['source_run']);fixtures=Path(old_plan['fixtures']);resident=Path(old_plan['resident_run']);a.case=old_plan.get('case','uniform')
 packed(out/'state.json.gz',state)
 if not resumed:packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),source_run=str(source),fixtures=str(fixtures),resident_run=str(resident),case=a.case,copies=2,blocks=48,replays=8,arms=['original','selected','native-source','native-zlib'],orders='all24 permutations twice per guest, cyclic rotation every replay; reverse object allocation and base orders in copy2',scope=f'fixed {a.case} pack from2MiB preselected input and existing compiled CRC candidate; public zlib API fixture, unmodified Git; no new agent decision, compiler run or verifier change'))
 for name in ['run.py','report.py','control.cpp']:(out/((('resumed-'if resumed else'')+name)+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 w=out/'work'
 try:
  while shutil.disk_usage(ROOT).free<512_000_000:
   state['free_bytes']=shutil.disk_usage(ROOT).free;packed(out/'state.json.gz',state);time.sleep(30)
  w.mkdir();state['phase']='preparation';packed(out/'state.json.gz',state);names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so'};restored=retained_work_members(source,names)
  for name,data in restored.items():(w/name).write_bytes(data)
  (out/'source-context.json.gz').write_bytes((source/'context.json.gz').read_bytes())
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
  for name,target in [('control.cpp','resident-control.cpp'),('support.h','support.h')]:(w/target).write_bytes(gzip.decompress((resident/(name+'.gz')).read_bytes()))
  for directory in [w/'archive/experiments/rt-component-runtime/sha-init',w/'runtime/link/compiled']:directory.mkdir(parents=True)
  for name in ['manager.h','bound.h','fixture.h']:(w/'archive/experiments/rt-component-runtime/sha-init'/name).write_bytes((w/name).read_bytes())
  for name in ['load.h','link.h']:(w/'runtime/link/compiled'/name).write_bytes((w/name).read_bytes())
  (out/'fixture.json.gz').write_bytes((fixtures/('fixture-'+a.case+'.json.gz')).read_bytes());wanted={f'work/{a.case}/{name}'for name in ['input.pack','expected.idx','expected.hash']};found=set()
  with tarfile.open(fixtures/'work.tar.gz','r|gz')as archive:
   for member in archive:
    if member.name in wanted:(w/Path(member.name).name).write_bytes(archive.extractfile(member).read());found.add(member.name)
  if found!=wanted:raise FileNotFoundError('retained fixture inputs incomplete')
  includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];lib=IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',lib,'-lelf','-lz','-lzstd','-o',w/'control'],'controller')
  packed(out/'input-readback.json.gz',dict(all_byte_equal=all((w/n).read_bytes()==v for n,v in restored.items()),reused_objects=len(restored)))
  path=ROOT/'archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py';spec=importlib.util.spec_from_file_location('balanced_crc_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={n:w/n for n in names|{'control','input.pack','expected.idx','expected.hash'}};files['git']=Path('/usr/bin/git');files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for name in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[name]=Path('/lib/x86_64-linux-gnu',name).resolve()
  for copy in [1,2]:
   label='copy-'+str(copy);state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',files,f'/control {copy} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800)
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' stopped at actual failure')
   print(label+' complete',flush=True)
  state.update(complete=True,phase='complete')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  if w.exists():
   with tarfile.open(out/'work.tar.gz','w:gz')as archive:
    for entry in w.iterdir():
     if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  argv=[sys.executable,str(HERE/'report.py'),str(out)]
  if a.report_dir:argv+=['--report-dir',str(a.report_dir.resolve())]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
