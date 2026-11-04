#!/usr/bin/env python3
"""Measure three previously near-native recipes and the highest-CPU recipe at 8/16/32 callers."""
import argparse,csv,io,gzip,importlib.util,json,os,subprocess,sys,tarfile,tempfile,time,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'archive/experiments/rt-component-runtime'))
from run_minmax import retained_work_members,CANONICAL
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode()))
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def selection_bytes(path):return gzip.decompress(path.read_bytes())if path.suffix=='.gz'else path.read_bytes()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--scale-run',type=Path,default=ROOT/'results/wk-witnessed-cpu-scale-20261022-02');p.add_argument('--dentry-run',type=Path,default=ROOT/'results/wk-witnessed-readonly-20261022-01');p.add_argument('--pid-run',type=Path,default=ROOT/'results/wk-witnessed-pid-dentry-20261022-01');p.add_argument('--raw-root',type=Path,default=Path('/var/tmp/ebpfos-wk-raw'));p.add_argument('--work-root',type=Path,default=Path('/var/tmp/ebpfos-wk-eval-work'));p.add_argument('--selection-report',type=Path,default=ROOT/'archive/experiments/eval/witnessed-joint-populations-20261022/results.csv');p.add_argument('--report-dir',type=Path,default=HERE);a=p.parse_args();started=time.monotonic_ns();out=a.out.absolute();out.parent.mkdir(parents=True,exist_ok=True);a.raw_root.mkdir(parents=True,exist_ok=True);out.symlink_to(Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.raw_root)),target_is_directory=True);a.work_root.mkdir(parents=True,exist_ok=True);work=Path(tempfile.mkdtemp(prefix=out.name+'-',dir=a.work_root));(out/'work').symlink_to(work,target_is_directory=True)
 catalog=record(a.scale_run/'plan.json.gz');assert len(catalog['functions'])==27;sources={k:Path(v)for k,v in catalog['sources'].items()};sources.update({'dentry':a.dentry_run.absolute(),'pid-dentry':a.pid_run.absolute()});functions=dict(catalog['functions']);functions.update({'dentry':'d_op_flags','pid-dentry':'pid_delete_dentry'});assert len(set(functions.values()))==29
 selection=selection_bytes(a.selection_report);prior=list(csv.DictReader(io.StringIO(selection.decode())));prices=[row for row in prior if row['kind']=='population_summary'and row['cost_kind']=='marginal'and row['clock']=='task-clock'];eligible={name for name in functions.values()if len([row for row in prices if row['function']==name])==5 and all(row['ratio_available']=='1'and float(row['ratio_median_worst'])<=1.1 for row in prices if row['function']==name)};heavy=max(prices,key=lambda row:float(row['compiled_ns_max']))['function'];assert len(eligible)==3 and heavy not in eligible;chosen=eligible|{heavy};functions={k:v for k,v in functions.items()if v in chosen};sources={k:sources[k]for k in functions};assert len(functions)==4;(out/'selection-report.csv.gz').write_bytes(gzip.compress(selection));state=dict(complete=False,KVM_boots=0,phase='restore',runner_pid=os.getpid());packed(out/'state.json.gz',state)
 plan=dict(sources={k:str(v)for k,v in sources.items()},functions=functions,counts=[0,1,1024,16384],workers=[8,16,32],max_workers=32,guest_cpus=8,clock='hpet',copies=2,blocks=48,replays=16,arms=['native','compiled-a','compiled-b','compiled-c'],selected_before_run_ns=time.time_ns(),controlled_names=29,new_names=0,measured_functions=4,selection_near_native=sorted(eligible),selection_highest_CPU=heavy,scope='Four deliberately selected unchanged private recipes, not a representative sample;three recipes within10percent native CPU in every prior1/2/4/8/16 population plus highest prior compiled CPU recipe;8/16/32 callers on8 guest CPUs;only capacity,populations and boundary count change;sequential guests reverse fixture,allocation,permutation orders;full-request task-clock and wall include loop,test API and coordination variance;no isolated body price,new coverage,live state or agent credit');packed(out/'plan.json.gz',plan);packed(out/'host-load.json.gz',dict(cpus=os.cpu_count(),loadavg=os.getloadavg(),isolated=False))
 for name in ['run.py','control.cpp','report.py','audit.py']:
  if(HERE/name).exists():(out/(name+'.gz')).write_bytes(gzip.compress((HERE/name).read_bytes()))
 def command(label,argv):
  before=time.monotonic_ns();r=subprocess.run(list(map(str,argv)),cwd=ROOT,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr));packed(out/(label+'.json.gz'),dict(returncode=r.returncode,elapsed_ns=time.monotonic_ns()-before,argv=list(map(str,argv))));r.check_returncode();return r.stdout
 try:
  files={};images=set();readbacks=[]
  for label,source in sources.items():
   context=record(source/'untimed/context.json.gz');images.add(context['image']);(out/(label+'-context.json.gz')).write_bytes((source/'untimed/context.json.gz').read_bytes());object_bytes=gzip.decompress((source/'untimed/0.o.gz').read_bytes());(work/(label+'.o')).write_bytes(object_bytes);files[label+'.o']=work/(label+'.o');native=work/label;native.mkdir();restored=retained_work_members(source/'untimed',{'native.o','native-source.o'})
   for name,data in restored.items():(native/name).write_bytes(data)
   template=gzip.decompress((source/'paired/control.cpp.gz').read_bytes());(native/'paired-control.cpp').write_bytes(template);command(label+'-controller',['clang++-18','-O2','-Wall','-Wextra','-Werror','-static','-I',native,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'control.cpp',native/'native.o',native/'native-source.o',CANONICAL/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',work/(label+'-control')]);files[label+'-control']=work/(label+'-control');readbacks.append(dict(fixture=label,compiled_bytes_equal=object_bytes==(work/(label+'.o')).read_bytes(),native_files_equal=all((native/n).read_bytes()==v for n,v in restored.items()),template_equal=template==(native/'paired-control.cpp').read_bytes(),source=str(source)))
  assert len(images)==1;packed(out/'input-readback.json.gz',readbacks)
  path=ROOT/'archive/experiments/eval/git-crc-mixed-scale-20261021/guest.py';transport=module('small_pop_guest',path);(out/'transport.py.gz').write_bytes(gzip.compress(path.read_bytes()));path=ROOT/'archive/experiments/eval/witnessed-request-scale-20261021/run.py';launch=module('small_pop_launch',path);(out/'shared-launch.py.gz').write_bytes(gzip.compress(path.read_bytes()))
  for copy in [1,2]:
   labels=list(functions)[::1 if copy==1 else-1];state.update(phase='copy-'+str(copy),KVM_boots=state['KVM_boots']+1);packed(out/'state.json.gz',state);transport.guest(out,work,Path(next(iter(images))),files,launch.launch(copy,labels,'hpet'),'copy-'+str(copy),timeout=7200)
   for label in labels:
    if gzip.decompress((out/f'copy-{copy}'/(label+'-control.rc.gz')).read_bytes()).strip()!=b'0':raise RuntimeError(f'copy-{copy}/{label} stopped at actual failure')
   print('copy-'+str(copy)+' complete',flush=True)
  path=ROOT/'archive/experiments/eval/witnessed-fault-scale-20261021/audit.py';reader=module('small_pop_calls',path);(out/'source-call-reader.py.gz').write_bytes(gzip.compress(path.read_bytes()));reader.audit(out);state.update(phase='archiving')
 except Exception as error:state.update(phase='stopped',error=str(error));(out/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));print(str(error),flush=True)
 finally:
  packed(out/'clock.json.gz',dict(ns=time.monotonic_ns()-started));packed(out/'state.json.gz',state)
  with tarfile.open(out/'work.tar.gz.partial','w:gz')as archive:
   for entry in work.iterdir():
    if not entry.name.endswith('-guest'):archive.add(entry,arcname='work/'+entry.name)
  (out/'work.tar.gz.partial').replace(out/'work.tar.gz')
  if state['phase']=='archiving':state.update(complete=True,phase='complete')
  packed(out/'state.json.gz',state)
 if not state['complete']:raise SystemExit(1)
 if(HERE/'report.py').exists():
  for name,args in [('report.py',['--report-dir',a.report_dir]),('audit.py',['--report',a.report_dir/'results.csv'])]:subprocess.run([sys.executable,HERE/name,out,*args],cwd=ROOT,check=True)
if __name__=='__main__':main()
