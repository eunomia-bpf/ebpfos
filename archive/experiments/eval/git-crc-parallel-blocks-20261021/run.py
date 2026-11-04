#!/usr/bin/env python3
"""Compile a two-stream block CRC; stop rejected proposals after qualification."""
import argparse,datetime,gzip,importlib.util,json,subprocess,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-linked-bodies-20261021-01/compiler-snapshot');p.add_argument('--source-run',type=Path,default=ROOT/'results/wk-git-crc-frozen-refresh-20261021-01');p.add_argument('--fixtures',type=Path,default=ROOT/'results/wk-git-crc-source-pack-20261020-01');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--authoring-start',help='UTC ISO start of the charged current proposal prefix');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();build=out/'compiled';build.mkdir();a.work_root.mkdir(parents=True,exist_ok=True);scratch=Path(mkdtemp(prefix=out.name+'-',dir=a.work_root.resolve()));work=scratch/'compiled';now=time.time_ns();authoring=int(datetime.datetime.fromisoformat(a.authoring_start).timestamp()*1e9)if a.authoring_start else now
 with gzip.open(a.source_run/'compiled-1/decision.csv.gz','rt')as stream:
  import csv
  history=int(next(csv.DictReader(stream))['fee_ns'])
 with gzip.open(a.source_run/'compiled-2/decision.csv.gz','rt')as stream:history=max(history,int(next(csv.DictReader(stream))['fee_ns']))
 plan=dict(selected_before_run_ns=now,authoring_start_ns=authoring,source_run=str(a.source_run.resolve()),compiler=str(a.compiler.resolve()),fixtures=str(a.fixtures.resolve()),history_charge_ns=history,baseline='four-byte slicing (4096 readonly table bytes), unchanged four-byte control',proposal='two independent 64-byte slicing4 streams per 128-byte block; linear zero-byte shift combines results;8192 readonly table bytes; same complete typed export and owned fields',proposal_report_intro='A complete C++ CRC variant processes each 128-byte block as two independent 64-byte streams and combines their CRCs with a linear zero-byte shift, using 8 KiB tables and unchanged typed export/owned state.',native='unchanged canonical Linux byte-table CRC through the original public adapter, plus default zlib',future_jobs=8192,scope='new complete C++ source proposal; no compiler idiom or verifier change; current authoring/build prefix charged; same fixed two-control rule and horizon; rejected proposals stop after qualification, no future jobs or credit')
 packed(out/'external-scratch.json.gz',dict(backing=str(scratch),scope='regenerable compiler/guest work external; raw compressed evidence stays under --out; no canonical IR/BTF/image copy'))
 packed(out/'proposal-plan.json.gz',plan);state=dict(complete=False,phase='compile',KVM_boots=0);packed(out/'state.json.gz',state)
 for name in ['run.py','report.py','candidate.cpp','native-check.cpp']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 helper=HERE.parent/'git-crc-agent-20261020/prepare.py';(out/'executed-prepare.py.gz').write_bytes(gzip.compress(helper.read_bytes()));(out/'baseline.cpp.gz').write_bytes(gzip.compress((helper.parent/'candidate.cpp').read_bytes()))
 for name in ['api.h','component.cpp','caller.cpp','provider.cpp','test_native.cpp','test_linkage.py']:(build/(name+'.gz')).write_bytes(gzip.compress((helper.parent/name).read_bytes()))
 try:
  spec=importlib.util.spec_from_file_location('parallel_blocks_crc_prepare',helper);prepare=importlib.util.module_from_spec(spec);spec.loader.exec_module(prepare)
  w=prepare.prepare(build,a.compiler.resolve(),a.source_run.resolve(),65536,candidate=HERE/'candidate.cpp',baseline=helper.parent/'candidate.cpp',work=work)
  (build/'work').symlink_to(w,target_is_directory=True)
  check=['clang++-18','-O2','-I',helper.parent,HERE/'native-check.cpp',w/'native-source.o',w/'candidate-native.o','-lz','-o',w/'extended-native'];result=subprocess.run(list(map(str,check)),capture_output=True);(build/'extended-native-build.log.gz').write_bytes(gzip.compress(result.stdout+result.stderr));result.check_returncode();result=subprocess.run([w/'extended-native'],capture_output=True);(build/'extended-native.csv.gz').write_bytes(gzip.compress(result.stdout));(build/'extended-native.stderr.gz').write_bytes(gzip.compress(result.stderr));result.check_returncode()
  for arm in ['base','unchanged','proposal']:
   symbols=subprocess.run(['llvm-nm-18','--format=posix','--print-size',w/(arm+'.o')],capture_output=True,check=True);(build/(arm+'-symbols.log.gz')).write_bytes(gzip.compress(symbols.stdout+symbols.stderr))
  with tarfile.open(build/'work.tar.gz','w:gz')as archive:
   for entry in w.iterdir():archive.add(entry,arcname='work/'+entry.name)
  prefix=time.time_ns()-authoring;packed(out/'current-prefix.json.gz',dict(ns=prefix,scope='all elapsed current authoring/planning/host build through completed immutable inputs; no timed future jobs deducted here'))
  state['phase']='qualification and future';packed(out/'state.json.gz',state)
  result=subprocess.run([sys.executable,HERE.parent/'git-crc-four-steps-20261021/qualify.py','--out',out/'resident','--source-run',build,'--fixtures',a.fixtures.resolve(),'--work-root',a.work_root.resolve(),'--history-charge-ns',str(history),'--current-prefix-ns',str(prefix),'--scope',plan['scope'],'--report-dir',ROOT/'.build/wk-whole-kernel/parallel-blocks-resident-child'/out.name],cwd=ROOT)
  child=json.loads(gzip.decompress((out/'resident/state.json.gz').read_bytes()));state.update(complete=child['complete'],phase=child['phase'],KVM_boots=child['KVM_boots'],returncode=result.returncode)
  if child.get('error'):state['error']=child['error']
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state)
  if not(out/'current-prefix.json.gz').exists():packed(out/'current-prefix.json.gz',dict(ns=time.time_ns()-authoring,scope='elapsed current authoring/planning/build through stopped attempt; no timed future credit'))
  if work.exists()and not(build/'work').exists():(build/'work').symlink_to(work,target_is_directory=True)
  if(build/'work').exists()and not(build/'work.tar.gz').exists():
   with tarfile.open(build/'work.tar.gz','w:gz')as archive:
    for entry in(build/'work').iterdir():archive.add(entry,arcname='work/'+entry.name)
  argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(argv,cwd=ROOT,check=True)
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
