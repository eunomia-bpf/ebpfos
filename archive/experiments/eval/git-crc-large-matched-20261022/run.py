#!/usr/bin/env python3
"""Compare retained compiled/native four-byte CRC on16MiB jobs at8/16 callers."""
import argparse,gzip,importlib.util,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--matched-run',type=Path,default=ROOT/'results/wk-git-crc-matched-cpu-20261022-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-large-eight-20261022-01/fixtures');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();out=a.out.absolute();a.raw_root.mkdir(parents=True,exist_ok=True);out.parent.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True);started=time.monotonic_ns();state=dict(complete=False,KVM_boots=0,phase='preparation',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 plan=dict(source_run=str(a.source_run.absolute()),matched_run=str(a.matched_run.absolute()),fixtures=str(a.fixtures.absolute()),resident_run=str(a.matched_run.absolute()),selected_before_run_ns=time.time_ns(),cases=['uniform'],copies=2,workers=[8,16],arms=['original','selected','native-candidate','native-zlib'],mix_slots=['uniform']*4,blocks=24,replays=4,balanced_subsets=True,task_clock='PERF_COUNT_SW_TASK_CLOCK',CPU_scope='inherited child task-clock covers Git/descendants,excludes controller;may include host descheduling;wall includes fork/exec,counter setup,release/wait;readout/checks afterward',orders='all24 arm permutations per caller count,four rotating replays;copy2 reverses allocation/fanout/base orders;16 cyclic caller windows occur six times per arm/fanout',scope='same retained16MiB uniform pack and byte-identical compiled/native candidate and public zlib adapter;only C++ measurement pack routing and fanout set change;no native-kernel hook,new compiler/source algorithm,agent decision,qualification or reuse-net claim');packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
 for name in ['run.py','report.py','audit.py','control.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(label+'.json.gz'),dict(returncode=r.returncode,elapsed_ns=time.monotonic_ns()-before,argv=list(map(str,argv))));r.check_returncode();return r
 try:
  names={'base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','native-source.o','api.h','manager.h','bound.h','fixture.h','load.h','link.h','support.h','resident-control.cpp','wkcrc.so','candidate-native.o','test-native','candidate.cpp','provider.cpp','test_native.cpp'};names.update({'archive/experiments/rt-component-runtime/sha-init/'+n for n in ['manager.h','bound.h','fixture.h']});names.update({'runtime/link/compiled/'+n for n in ['load.h','link.h']});data=retained_work_members(a.matched_run,names)
  for name,value in data.items():q=w/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(value)
  (w/'test-native').chmod(0o755);(out/'source-context.json.gz').write_bytes((a.source_run/'context.json.gz').read_bytes());(out/'prior-control.cpp.gz').write_bytes((a.matched_run/'control.cpp.gz').read_bytes())
  fixtures=record(a.fixtures/'pack-fixtures.json.gz');packed(out/'pack-fixtures.json.gz',dict(uniform=fixtures['uniform']));pack=retained_work_members(a.fixtures,{'uniform.pack','uniform.expected.idx','uniform.expected.hash'})
  for name,value in pack.items():(w/name).write_bytes(value)
  includes=['-I',w,'-I',w/'archive/experiments/rt-component-runtime/sha-init','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-I',ROOT/'kernel/tools/include/uapi'];command('controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static',*includes,HERE/'control.cpp',IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'control']);packed(out/'input-readback.json.gz',dict(all_byte_equal=all((w/n).read_bytes()==v for n,v in data.items()),reused_objects=len(data),matched_native_artifacts_reused=True));command('host-native-differential',[w/'test-native'])
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('large_matched_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={n:w/n for n in ['base.o','unchanged.o','proposal.o','manager.o','required.bin','candidate.bin','wkcrc.so','test-native','control',*pack]};files['git']=Path('/usr/bin/git');files['ld.so']=Path('/lib64/ld-linux-x86-64.so.2').resolve()
  for name in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[name]=Path('/lib/x86_64-linux-gnu',name).resolve()
  for copy in [1,2]:
   label=f'uniform-{copy}';state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,w,IMAGE/'arch/x86/boot/bzImage',files,f'/test-native > /output/native-differential.csv\necho $? > /output/native-differential.rc\n/control {copy} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc',label,timeout=1800)
   if gzip.decompress((out/label/'control.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(label+' stopped;actual raw failure retained')
   print(label+' complete',flush=True)
  state.update(phase='archiving')
 except Exception as error:state.update(phase='stopped',error=str(error));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as t:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):t.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 subprocess.run([sys.executable,HERE/'report.py',out,'--report-dir',a.report_dir],cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
if __name__=='__main__':main()
