#!/usr/bin/env python3
"""Compile the unchanged witnessed allocator metadata body; price only after admission."""
import argparse,csv,gzip,hashlib,io,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];BASE=HERE.parent/'witnessed-pure-20261020'
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--compiler',type=Path,default=ROOT/'results/wk-witnessed-contract-refresh-20261021-02/compiler-snapshot');p.add_argument('--prior-setup-run',type=Path,action='append',default=[]);p.add_argument('--selected-run',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();start=time.monotonic_ns();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);w=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(w,target_is_directory=True)
 state=dict(complete=False,compiled=False,paired_complete=False,KVM_attempts=0,phase='preparation',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 plan=dict(function='pcpu_block_update',compiler=str(a.compiler.absolute()),selected_run=str(a.selected_run.absolute()),selected_before_run_ns=time.time_ns(),baseline_controlled_names=29,denominator=279,owned_bytes=32,input_classes=8,record=[32,64,64,256,0,0,64,1024],starts=[0,128,512,384,960,128,128,0],ends=[32,192,576,512,1024,144,160,1024],scope='unchanged canonical body; complete private8-int metadata record; finite bounded free intervals and all32 output bytes hashed; original two memory-none TZCNT assemblies retained for standard compiler lifting; no live per-CPU allocator, native entry, pass or verifier change; recipe,loop,hash and test API included; no new agent decision or credit');packed(out/'plan.json.gz',plan)
 plan['prior_setup_runs']=[];packed(out/'plan.json.gz',plan)
 if a.prior_setup_run:
  plan['prior_setup_runs']=[str(x.absolute())for x in a.prior_setup_run];packed(out/'plan.json.gz',plan);packed(out/'prior-setup-exits.json.gz',[record(x/'supervisor-exit.json.gz')for x in a.prior_setup_run])
 for name in ['run.py','driver.cpp','pcpu_block.h','functions.txt','report.py','audit.py','supervise.py']:(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  begin=time.monotonic_ns();q=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));packed(out/(label+'.json.gz'),dict(argv=list(map(str,argv)),returncode=q.returncode,elapsed_ns=time.monotonic_ns()-begin));return q
 try:
  with tarfile.open(a.selected_run/'work.tar.gz','r:gz')as archive:
   rows=list(csv.DictReader(io.StringIO(archive.extractfile('work/selected/functions-0.tsv').read().decode()),delimiter='\t'));row=next(x for x in rows if x['function']==plan['function']);data=archive.extractfile('work/selected/'+row['id']+'.bc').read()
  (w/'selected.bc').write_bytes(data);(out/'canonical-selected.bc.gz').write_bytes(gzip.compress(data));packed(out/'selected-row.json.gz',row)
  sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'));from run_minmax import retained_work_members
  abi=w/'export_abi';abi.write_bytes(retained_work_members(a.selected_run,{'export_abi'})['export_abi']);abi.chmod(0o755);command('source-abi',[abi,w/'selected.bc',w/'source.bc']).check_returncode();(out/'source.bc.gz').write_bytes(gzip.compress((w/'source.bc').read_bytes()))
  bundle=w/'fixture-source';bundle.mkdir()
  names=['driver.cpp','control.cpp','report.py','filter.cpp','owned_memory.h','sched_graph.h','inode_flags.h','vm_stat.h','anon_merge.h','name_to_int.h','dentry_ops.h','proc_dentry.h','child_wait.h','nofault_addrs.h','license.cpp']
  for name in names:(bundle/name).write_bytes((HERE/name).read_bytes()if name=='driver.cpp'else(BASE/name).read_bytes())
  (bundle/'pcpu_block.h').write_bytes((HERE/'pcpu_block.h').read_bytes())
  original=(BASE/'run.py').read_bytes();(out/'base-run.py.gz').write_bytes(gzip.compress(original));text=original.decode().replace('chacha','pcpu_block').replace('ROOT=HERE.parents[2]','ROOT=Path('+repr(str(ROOT))+')').replace('sys.path.insert(0,str(HERE.parent))',"sys.path.insert(0,str(ROOT/'archive/experiments/eval'))");lines=text.splitlines()
  for i,line in enumerate(lines):
   if line.startswith('  context=')and i and lines[i-1].strip()=='if a.pcpu_block:':lines[i]="  context=json.loads(gzip.decompress((out/'context.json.gz').read_bytes()));context.update(fixture='pcpu-private-metadata',owned_protocol='pcpu-block32-eight-intervals-v1',scope='complete private32-byte metadata;8 bounded interval classes;all bytes hashed;original memory-none TZCNT assembly retained;no live allocator or source/pass/verifier change');packed(out/'context.json.gz',json.dumps(context).encode())"
  text='\n'.join(lines)+'\n';(bundle/'run.py').write_text(text)
  launch=w/'invoke-fixture.py';launch.write_text("from pathlib import Path\nsource=Path("+repr(str(bundle/'run.py'))+")\nns={'__file__':str(source),'__name__':'_wk_fixture'}\nexec(compile(source.read_bytes(),str(source),'exec'),ns)\nns['ROOT']=Path("+repr(str(ROOT))+")\nns['main']()\n")
  state.update(phase='compile');packed(out/'state.json.gz',state)
  q=command('compile',[sys.executable,launch,'--out',out/'untimed','--compiler',a.compiler,'--functions',HERE/'functions.txt','--source-ir',out/'source.bc.gz','--pcpu_block','--compiled-unit-bodies','--compose-ir','--outer-clock','--scale-counts','--compile-only','--work-root',a.work_root,'--report-dir',out/'untimed-report'])
  rows=list(csv.DictReader(gzip.open(out/'untimed/manifest.csv.gz','rt')));packed(out/'compiler-results.json.gz',rows);state['compiled']=q.returncode==0 and len(rows)==1 and rows[0]['status']=='ready'
  if state['compiled']:
   with tarfile.open(out/'untimed/work.tar.gz','w:gz')as archive:
    for entry in(out/'untimed/work').iterdir():archive.add(entry,arcname='work/'+entry.name)
   state.update(phase='paired KVM');packed(out/'state.json.gz',state)
   q=command('paired',[sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/run.py','--out',out/'paired','--single-code',out/'untimed','--function',plan['function'],'--scale-counts','--outer-only','--work-root',a.work_root,'--report-dir',out/'paired-report']);child=record(out/'paired/state.json.gz');state.update(KVM_attempts=child['KVM_boots'],paired_complete=child['complete'],paired_returncode=q.returncode)
  state.update(complete=True,phase='actual outcomes retained')
 except Exception as error:state.update(phase='stopped',error=str(error));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'state.json.gz',state);packed(out/'clock.json.gz',dict(elapsed_ns=time.monotonic_ns()-start))
  if(out/'untimed/work').exists():
   with tarfile.open(out/'untimed/work.tar.gz','w:gz')as archive:
    for entry in(out/'untimed/work').iterdir():archive.add(entry,arcname='work/'+entry.name)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in w.iterdir():archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
 if not state['complete']:raise SystemExit(1)
if __name__=='__main__':main()
