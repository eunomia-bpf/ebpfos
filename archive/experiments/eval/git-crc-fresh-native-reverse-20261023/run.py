#!/usr/bin/env python3
"""Repeat native futures candidate first on the fixed agent's fresh pack."""
import argparse,csv,gzip,importlib.util,io,json,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--native-source-run',type=Path,default=ROOT/'results/wk-git-crc-dense-native-20261023-01');p.add_argument('--agent-run',type=Path,default=ROOT/'results/wk-git-crc-agent8-fresh-20261023-02');p.add_argument('--previous-native-run',type=Path,default=ROOT/'results/wk-git-crc-fresh-native-20261023-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));a=p.parse_args();start=time.monotonic_ns();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True)
 cases=[dict(copy=copy,arm=arm,label=f'copy-{copy}-native-'+('candidate'if arm else'original'))for copy,arm in [(1,1),(1,0)]]
 plan=dict(previous_native_run=str(a.previous_native_run.resolve()),native_source_run=str(a.native_source_run.resolve()),agent_run=str(a.agent_run.resolve()),selected_before_run_ns=time.time_ns(),callers=32,guest_cpus=8,future_jobs=16384,batches=512,cases=cases,scope='two further native-only guests reverse native guest order,candidate then original,and worker launch order;unchanged source controller;retain first two native references;one compiled agent pair held fixed,not two independent agent decisions;one complete16384-job future each at32 callers on8 CPUs;counter-free controller unchanged byte for byte;seven native artifacts and eleven application files unchanged;production pack/index/hash identical to the fresh agent run;CPU cost unmeasured;full native standalone references charge full preparation and whole-study archive/initial-readback remainder,nonadditive conservative costs;algorithm-matched comparisons only;separate epochs and one reference per algorithm,not causal attribution or uncertainty bounds;no new BPF load,agent decision,candidate,controlled function or isolated call price;full native study cost kept separate from retained agent study')
 packed(out/'display-reference.json.gz',{key:str(value.absolute().relative_to(ROOT))if value.absolute().is_relative_to(ROOT)else str(value.absolute())for key,value in [('agent_run',a.agent_run),('previous_native_run',a.previous_native_run)]})
 packed(out/'plan.json.gz',plan);state=dict(complete=False,KVM_boots=0,phase='preparation');packed(out/'state.json.gz',state)
 for n in ['run.py','control.cpp','supervise.py']:(out/(n+'.gz')).write_bytes(gzip.compress((HERE/n).read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();q=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));packed(out/(label+'.json.gz'),dict(argv=list(map(str,argv)),returncode=q.returncode,elapsed_ns=time.monotonic_ns()-before));q.check_returncode()
 try:
  (out/'previous-controller.cpp.gz').write_bytes((a.previous_native_run/'control.cpp.gz').read_bytes())
  (out/'previous-reference-report.csv.gz').write_bytes((a.previous_native_run/'report.csv.gz').read_bytes())
  names={'wkcrc-original.so','wkcrc.so','test-native','native-source.o','candidate-native.o','provider.cpp','candidate.cpp'};native=retained_work_members(a.native_source_run,names)
  for n,v in native.items():(w/n).write_bytes(v)
  (w/'test-native').chmod(0o755)
  fixtures=retained_work_members(a.agent_run,{'heldout'+s for s in ['.pack','.expected.idx','.expected.hash']})
  for n,v in fixtures.items():(w/n).write_bytes(v)
  for n in ['fixtures.json.gz','fixture-disjointness.json.gz']:(out/n).write_bytes((a.agent_run/n).read_bytes())
  for src,dst in [('report.csv.gz','agent-report.csv.gz'),('independent-controls.json.gz','agent-controls.json.gz'),('plan.json.gz','agent-plan.json.gz')]:(out/dst).write_bytes((a.agent_run/src).read_bytes())
  command('controller',['clang++-18','-std=c++17','-O2','-Wall','-Wextra','-Werror','-static',HERE/'control.cpp','-o',w/'control']);preparation=time.monotonic_ns()-start;packed(out/'preparation.json.gz',dict(ns=preparation))
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';spec=importlib.util.spec_from_file_location('native_future_transport',path);transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));files={n:w/n for n in ['control','wkcrc-original.so','wkcrc.so','test-native',*fixtures]};files.update(git=Path('/usr/bin/git'),**{'ld.so':Path('/lib64/ld-linux-x86-64.so.2').resolve()})
  for n in ['libpcre2-8.so.0','libz.so.1','libc.so.6','libstdc++.so.6','libgcc_s.so.1','libm.so.6','libbpf.so.1','libelf.so.1','libzstd.so.1']:files[n]=Path('/lib/x86_64-linux-gnu',n).resolve()
  for case in cases:
   label=case['label'];state.update(phase=label,KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);before=time.monotonic_ns();transport.guest(out,w,IMAGE,files,f"/test-native > /output/native-differential.csv\necho $? > /output/native-differential.rc\n/control {case['copy']} {case['arm']} > /output/stdout 2> /output/stderr\necho $? > /output/control.rc",label,timeout=1800)
   for n in ['control.rc.gz','native-differential.rc.gz']:
    if gzip.decompress((out/label/n).read_bytes()).strip()!=b'0':raise RuntimeError(label+' failed;actual raw retained')
   assert table(out/label/'complete.csv.gz')==[dict(complete='1',errors='0')]and len(table(out/label/'jobs.csv.gz'))==16384 and len(table(out/label/'batches.csv.gz'))==512;packed(out/(label+'-elapsed.json.gz'),dict(ns=time.monotonic_ns()-before,scope='guest construction,execution,extraction and initial complete/count readback'));print(label+' complete',flush=True)
  state.update(phase='archiving')
 except Exception as e:state.update(phase='stopped',error=str(e));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(e),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-start));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if not state['complete']:raise SystemExit(1)
 subprocess.run([sys.executable,HERE/'audit.py',out],cwd=ROOT,check=True)
if __name__=='__main__':main()
