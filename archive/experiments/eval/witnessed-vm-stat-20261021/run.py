#!/usr/bin/env python3
"""Exercise original VM accounting on a complete private source object."""
import argparse,csv,gzip,importlib.util,json,subprocess,sys,tarfile,time,traceback
from pathlib import Path
from tempfile import mkdtemp
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];FUNCTION='vm_stat_account'
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--relocate-idle-build-tools',action='store_true');p.add_argument('--report-dir',type=Path);a=p.parse_args();out=a.out.resolve();out.mkdir();started=time.monotonic();state=dict(complete=False,compiled=False,paired_complete=False,KVM_boots=0,native_checked=0,phase='compile');packed(out/'state.json.gz',state)
 packed(out/'plan.json.gz',dict(function=FUNCTION,selected_before_run_ns=time.time_ns(),compiler=str(a.compiler.resolve()),baseline_priced=23,denominator=279,prior_stop='needs owned writable mm counters, outside scalar protocols',input_domain='complete1216-byte source mm layout;16 flags/eight bounded signed page deltas; four positive initialized counters; private quiescent state, no live process context',observed='all four64-bit accounting counters',scope='new finite input fixture; original Linux body and standard source ABI conversion; no compiler rule, source optimization or verifier change'))
 for name in ['run.py','report.py','native-check.cpp','audit.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic();r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(label+'.json.gz'),dict(returncode=r.returncode,seconds=time.monotonic()-before,argv=list(map(str,argv))));return r
 try:
  if a.relocate_idle_build_tools:
   helper=HERE.parent/'witnessed-inode-scale-20261021/run.py';spec=importlib.util.spec_from_file_location('vm_stat_idle_storage',helper);storage=importlib.util.module_from_spec(spec);spec.loader.exec_module(storage);(out/'storage-helper.py.gz').write_bytes(gzip.compress(helper.read_bytes()));storage.relocate(out,epochs=['20261021T062848Z'])
  names=out/'functions.txt';names.write_text(FUNCTION+'\n');a.work_root.mkdir(parents=True,exist_ok=True);selection=Path(mkdtemp(prefix=out.name+'-selected-',dir=a.work_root.resolve()))/'selected';selector=a.compiler.resolve()/'units'
  if not selector.is_file():
   census=a.compiler.resolve()if(a.compiler/'identity.json.gz').is_file()else ROOT/'results'/('wk-'+a.compiler.name);selector=selection.parent/'units';selector.write_bytes(gzip.decompress((census/'compiler/units.gz').read_bytes()));selector.chmod(0o755)
  command('select-source',[selector,'--input','/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc','--out',selection,'--select-function='+FUNCTION]).check_returncode();selected=list(selection.glob('*.bc'));assert len(selected)==1;(out/'selected-source-raw.bc.gz').write_bytes(gzip.compress(selected[0].read_bytes()))
  sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
  abi=selection.parent/'export_abi';abi.write_bytes(retained_work_members(ROOT/'results/wk-witnessed-pure-20261020-16',{'export_abi'})['export_abi']);abi.chmod(0o755);abi_source=selection.parent/'source-abi.bc';command('source-abi',[abi,selected[0],abi_source]).check_returncode();(out/'selected-source.bc.gz').write_bytes(gzip.compress(abi_source.read_bytes()));result=command('compile',[sys.executable,HERE.parent/'witnessed-pure-20261020/run.py','--out',out/'untimed','--compiler',a.compiler.resolve(),'--functions',names,'--work-root',a.work_root.resolve(),'--vm-stat','--source-ir',out/'selected-source.bc.gz','--compiled-unit-bodies','--compose-ir','--outer-clock','--compile-only','--scale-counts']);manifest=out/'untimed/manifest.csv.gz'
  if manifest.exists():
   with gzip.open(manifest,'rt')as stream:rows=list(csv.DictReader(stream))
   packed(out/'compiler-results.json.gz',rows);state['compiled']=result.returncode==0 and len(rows)==1 and rows[0]['status']=='ready'
  drivers=out/'untimed/work/drivers'
  if(drivers/'native.bc').exists()and manifest.exists()and rows and rows[0]['status']!='harness_stop':
   a.work_root.mkdir(parents=True,exist_ok=True);native=Path(mkdtemp(prefix=out.name+'-native-',dir=a.work_root.resolve()));(out/'native').mkdir();(out/'native/work').symlink_to(native,target_is_directory=True)
   for stem in ['native','native-source']:command('host-'+stem,['clang-18','-O2','-c',drivers/(stem+'.bc'),'-o',native/(stem+'.o')]).check_returncode()
   command('host-checker',['clang++-18','-O2',HERE/'native-check.cpp',native/'native.o',native/'native-source.o','-o',native/'check']).check_returncode();checked=command('host-differential',[native/'check']);checked.check_returncode();(out/'native.csv.gz').write_bytes(gzip.compress(checked.stdout))
   spec=importlib.util.spec_from_file_location('vm_stat_report',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);checks=reader.native_checks(checked.stdout);packed(out/'native-checks.json.gz',checks);state['native_checked']=checks['checked']
   with tarfile.open(out/'native/work.tar.gz','w:gz')as archive:
    for entry in native.iterdir():archive.add(entry,arcname='work/'+entry.name)
  if state['compiled']:
   state['phase']='paired';packed(out/'state.json.gz',state);result=command('paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',out/'paired','--single-code',out/'untimed','--function',FUNCTION,'--scale-counts','--outer-only','--work-root',a.work_root.resolve(),'--report-dir',ROOT/'.build/wk-whole-kernel/inode-flags-child'/out.name]);path=out/'paired/state.json.gz';child=json.loads(gzip.decompress(path.read_bytes()))if path.exists()else{};state.update(paired_returncode=result.returncode,KVM_boots=child.get('KVM_boots',0),paired_complete=child.get('complete',False))
   if child.get('error'):state['error']=child['error']
   if state['paired_complete']:command('source-call-readback',[sys.executable,HERE/'audit.py',out,'--work-root',a.work_root.resolve()]).check_returncode()
  state.update(complete=True,phase='reported all outcomes')
 except Exception as error:state.update(error=str(error),phase='stopped');(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
 finally:
  native_work=out/'native/work'
  if native_work.exists()and not(out/'native/work.tar.gz').exists():
   with tarfile.open(out/'native/work.tar.gz','w:gz')as archive:
    for entry in native_work.iterdir():archive.add(entry,arcname='work/'+entry.name)
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(seconds=time.monotonic()-started));argv=[sys.executable,HERE/'report.py',out]
  if a.report_dir:argv+=['--report-dir',a.report_dir.resolve()]
  subprocess.run(list(map(str,argv)),cwd=ROOT,check=True)
 if not state['complete']or state['compiled']and not state['paired_complete']:raise SystemExit(1)
if __name__=='__main__':main()
