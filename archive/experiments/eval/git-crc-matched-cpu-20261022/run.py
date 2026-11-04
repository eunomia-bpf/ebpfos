#!/usr/bin/env python3
"""Measure the unchanged compiled CRC candidate against its native C++ build."""
import argparse,gzip,importlib.util,json,shutil,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import command,retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--resident-run',type=Path,default=ROOT/'results/wk-git-crc-resident-refresh-20261021-01');p.add_argument('--delta-fixtures',type=Path,default=ROOT/'results/wk-git-crc-fresh-delta-20261021-02/fixtures');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path);p.add_argument('--prior-run',type=Path);p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));a=p.parse_args();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);backing=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root.resolve()));out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(backing,target_is_directory=True);source=a.source_run.resolve();fixtures=a.fixtures.resolve();resident=a.resident_run.resolve();started=time.monotonic();state=dict(complete=False,KVM_boots=0,phase='preparation');packed(out/'state.json.gz',state)
 cases=['mixed'];packed(out/'plan.json.gz',dict(selected_before_run_ns=time.time_ns(),source_run=str(source),fixtures=str(fixtures),delta_fixtures=str(a.delta_fixtures.resolve()),mix_slots=['uniform','uniform','source','delta'],resident_run=str(resident),cases=cases,copies=2,workers=[1,2,4,8,16],guest_vcpus=8,max_callers=16,placement='cyclic window starting at(4*block+replay)%16;caller CPU=caller%8;all16 windows occur six times per arm/fanout;16 callers oversubscribe8 vCPUs',balanced_subsets=True,task_clock='PERF_COUNT_SW_TASK_CLOCK',inherit=True,sampling=False,CPU_scope='child counter enabled before release and read after wait;Git plus descendant threads;controller CPU excluded;guest scheduled time can include host descheduling;wall includes counter open/enable but excludes readout',prior_run=str(a.prior_run.resolve())if a.prior_run else None,blocks=24,replays=4,arms=['original','selected','native-candidate','native-zlib'],orders='all24 arm permutations once per caller count;rotate all four arm positions across four replays;allocation,fanout and base orders reverse in copy2;all16 cyclic caller windows occur six times per arm/fanout',scope='8 guest CPUs;1/2/4/8/16 private callers;16 oversubscribes8 CPUs;fixed50percent uniform/25percent source/25percent delta job mix from retained packs; unchanged compiled CRC bodies and existing proposal through public zlib API and unmodified Git; native arm compiles the identical retained four-byte candidate C++ with clang++18 -O2 -fPIC; frozen public zlib adapter source relinked with that native body for both compiled/native modes; no native Linux-kernel hook; one private owner per worker/arm; batch makespan includes fork/exec, release and waiting; output checking outside timer; no agent decision or compiler change'))
 if a.prior_run:(out/'prior-concurrent.csv.gz').write_bytes((a.prior_run/'report.csv.gz').read_bytes())
 for name in ['run.py','report.py','control.cpp','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 a.work_root.mkdir(parents=True,exist_ok=True);w=out/'work';w.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve())),target_is_directory=True)
 try:
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','native-source.o'};restored=retained_work_members(source,names)
  for name,data in restored.items():(w/name).write_bytes(data)
  (out/'source-context.json.gz').write_bytes((source/'context.json.gz').read_bytes())
  for name in ['api.h','manager.h','bound.h','fixture.h','load.h','link.h']:(w/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
  for name,target in [('control.cpp','resident-control.cpp'),('support.h','support.h')]:(w/target).write_bytes(gzip.decompress((resident/(name+'.gz')).read_bytes()))
  for directory in [w/'archive/experiments/rt-component-runtime/sha-init',w/'runtime/link/compiled']:directory.mkdir(parents=True)
  for name in ['manager.h','bound.h','fixture.h']:(w/'archive/experiments/rt-component-runtime/sha-init'/name).write_bytes((w/name).read_bytes())
  for name in ['load.h','link.h']:(w/'runtime/link/compiled'/name).write_bytes((w/name).read_bytes())
  pack_fixtures={}
  for pack,origin,slot in [('uniform',fixtures,'uniform'),('source',fixtures,'source'),('delta',a.delta_fixtures.resolve(),'uniform')]:
   pack_fixtures[pack]=json.loads(gzip.decompress((origin/('fixture-'+slot+'.json.gz')).read_bytes()));wanted={f'work/{slot}/{name}'for name in ['input.pack','expected.idx','expected.hash']};found=set()
   with tarfile.open(origin/'work.tar.gz','r|gz')as archive:
    for member in archive:
     if member.name in wanted:
      name=Path(member.name).name;target=pack+('.pack'if name=='input.pack'else'.'+name);(w/target).write_bytes(archive.extractfile(member).read());found.add(member.name)
   if found!=wanted:raise FileNotFoundError(pack+' retained inputs incomplete')
  packed(out/'pack-fixtures.json.gz',pack_fixtures);packed(out/'fixture-mixed.json.gz',dict(pack_types=3,job_mix='50percent uniform,25percent source,25percent delta',routing='slots[block+worker mod4];same schedule across arms',scope='existing retained packs;new mixture schedule,not fresh data;no pooled isolated-call estimate'))
  includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];lib=IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
  command(out,['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',lib,'-lelf','-lz','-lzstd','-o',w/'control'],'controller')
  packed(out/'input-readback.json.gz',dict(all_byte_equal=all((w/n).read_bytes()==v for n,v in restored.items()),reused_objects=len(restored)))
  for name in ['candidate.cpp','provider.cpp','test_native.cpp']:(w/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
  command(out,['clang++-18','-std=c++17','-O2','-fPIC','-Dcrc32_le=wk_crc_candidate','-I',w,'-c',w/'candidate.cpp','-o',w/'candidate-native.o'],'native-candidate')
  command(out,['clang++-18','-std=c++17','-O2','-fPIC','-shared','-Dcrc32_le=wk_crc_candidate',*includes,w/'provider.cpp',w/'candidate-native.o','-Wl,-Bsymbolic','-l:libbpf.so.1','-o',w/'wkcrc.so'],'matched-provider')
  command(out,['clang++-18','-O2','-static','-I',w,w/'test_native.cpp',w/'native-source.o',w/'candidate-native.o','-lz','-o',w/'test-native'],'build-native-differential')
  command(out,[w/'test-native'],'host-native-differential')
  path=HERE.parent/'git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('concurrent_crc_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={n:w/n for n in (names-{'native-source.o'})|{'control','wkcrc.so','test-native'}};files['git']=Path('/usr/bin/git');files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for name in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[name]=Path('/lib/x86_64-linux-gnu',name).resolve()
  for copy in [1,2]:
   for case in cases[::1 if copy==1 else-1]:
    label=case+'-'+str(copy);state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);selected=dict(files,**{pack+suffix:w/(pack+suffix)for pack in ['uniform','source','delta']for suffix in ['.pack','.expected.idx','.expected.hash']});transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',selected,f'/test-native > /output/native-differential.csv\necho $? > /output/native-differential.rc\n/control {copy} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800)
    if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' stopped at actual failure')
    print(label+' complete',flush=True)
  state.update(complete=False,phase='archiving')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started))
  if w.exists():
   temporary=out/'work.tar.gz.partial'
   with tarfile.open(temporary,'w:gz')as archive:
    for entry in w.iterdir():
     if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
   temporary.replace(out/'work.tar.gz')
   if state['phase']=='archiving':state.update(complete=True,phase='complete')
   packed(out/'state.json.gz',state)
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,str(HERE/'audit.py'),str(out)],cwd=ROOT,check=True)
if __name__=='__main__':main()
