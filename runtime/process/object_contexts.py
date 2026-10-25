"""Check real memory-device file versions from workqueues and hard interrupts."""
import argparse,gzip,json,os,subprocess,sys
from pathlib import Path
from runtime.link.pipeline import ROOT
from runtime.link.source_module import build_versions,compile_units,compile_callbacks


def report(raw,out):
 import csv,io
 from runtime.measure.measurement import report_object_link,table
 records=[];kernel_calls=interrupts=0
 def add(backend,group,metric,value,unit,scope):records.append(dict(backend=backend,group=group,metric=metric,value=value,unit=unit,scope=scope))
 def read(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
 for backend in ['native','verified']:
  run=raw/(backend+'-final-ok')/'run';boot=run/'object-link'
  admission=report_object_link(run,raw/('measurement-'+backend))
  assert admission['refused_batches']==1 and admission[backend+'_publications']==1
  replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
  refused=next(r for r in replies if r.get('name') in ['changed-return','field-write'])
  assert refused['errno']==-91 and refused['kernel_publications']==0 and refused['reason']=='source_effects_differ'
  prepared=next(r for r in replies if r.get('name')=='private' and r['op']=='prepare')
  assert prepared['reason']=='shared_state_effects_equal' and prepared['replacement_verified']==(backend=='verified')
  for group,private in [('private','1'),('global','0')]:
   values=read(boot/('contexts-'+group+'.csv.gz'));assert len(values)==32
   assert len({(r['caller_pid'],r['held_fd']) for r in values})==1
   for i,row in enumerate(values):
    assert row['sample']==str(i) and row['phase']==('selected' if i==0 else 'cleared')
    assert row['worker_pid']!=row['caller_pid'] and row['worker_kernel']==row['interrupt_hard']=='1'
    assert row['worker_private']==row['interrupt_private']==private and row['calls']=='32' and row['errors']=='0'
    assert all(row[key]=='0' for key in ['user_held','user_fresh','worker_held','worker_fresh','interrupt_held','interrupt_fresh'])
   calls=sum(int(r['calls'])*4 for r in values);kernel_calls+=calls;interrupts+=len(values)
   add(backend,group,'kernel_file_calls',calls,'calls','workqueue and hard timer interrupt; held and worker-opened /dev/zero files; zero mismatches')
   add(backend,group,'hard_interrupts',len(values),'interrupts','in_hardirq observed for every timer callback; both operations are non-sleeping null_lseek')
   add(backend,group,'worker_is_kernel',1,'boolean','PF_KTHREAD set and mm absent; distinct PID from submitting process')
   add(backend,group,'held_target_is_private',int(private),'boolean','captured callback address differs from worker-opened global callback; that exact captured target is invoked')
   add(backend,group,'task_selection_cleared_requests',31,'requests','same file/PID remains bound after selection cleared; fresh user files use global operations')
  status=next(r for r in replies if r['op']=='status');assert status['code_units_alive']==0
  registry=json.loads(gzip.decompress((boot/'source-registry.json.gz').read_bytes()));assert not registry['leases']
  assert len(registry['contracts'])==1 and registry['contracts'][0]['owner']==''
  assert read(boot/'unload-observer.csv.gz')[0]['error']=='0'
  if backend=='native':assert read(boot/'unload-versions.csv.gz')[0]['error']=='0'
  add(backend,refused['name'],'source_refusal',-91,'errno','current reader retains operations-table callback returns; 0 to 7 is refused before publication' if refused['name']=='changed-return' else 'field write17 exceeds original range0; refused before publication')
  add(backend,'private','final_code_units_alive',0,'units','final file/view close and native module unload release code and source contracts')
 add('both','scope','semantic_change_tested',0,'boolean','source-equivalent versions only; '+('callback return change' if refused['name']=='changed-return' else 'field write range change')+' refused; earlier application benefit is separate')
 out.mkdir(parents=True,exist_ok=True);table(out,'results',records)
 return dict(kernel_file_calls=kernel_calls,hard_interrupts=interrupts,errors=0,source_refusals=2,semantic_change_tested=False)


def report_tables(raw,out):
 from runtime.measure.measurement import report_object_link,rows,table
 admission=report_object_link(raw/'run',raw/'measurement');assert admission['verified_publications']==admission['refused_batches']==1
 boot=raw/'run/object-link';replies=[json.loads(line) for line in gzip.decompress((boot/'object-session.jsonl.gz').read_bytes()).decode().splitlines()]
 records=[];calls=0
 for group in ['global','private']:
  values=rows(boot/('tables-'+group+'.csv.gz'));assert [int(row['files']) for row in values]==[64,256,512]
  assert len({row['pid'] for row in values})==1
  for row in values:
   count=int(row['files']);shared=int(row['shared_bytes']);copied=int(row['copy_bytes']);private=group=='private'
   assert row['errors']=='0' and row['kernel_worker']=='1' and int(row['version'])==(7 if private else 0)
   assert int(row['shared_tables'])==int(private) and int(row['calls'])==2*count and copied>0
   assert (shared>0 if private else shared==0)
   if private:assert shared==int(values[0]['shared_bytes']) and copied>shared
   calls+=int(row['calls'])
   records.append(dict(group=group,files=count,shared_tables=int(row['shared_tables']),shared_bytes=shared,copy_control_bytes=copied,duplicate_data_difference=copied-shared if private else '',reduction_percent=100*(1-shared/copied) if private else '',calls=int(row['calls']),version=int(row['version']),errors=0,scope='actual ksize slots; control copies stay allocated together and dispatch through copied slots; original table stays live; excludes file/view/code/metadata allocations and RSS'))
 status=[r for r in replies if r['op']=='status'];assert [r['programs_alive'] for r in status]==[1,0]
 assert next(r for r in replies if r.get('name')=='field-write')['errno']==-91
 registry=json.loads(gzip.decompress((boot/'source-registry.json.gz').read_bytes()));assert not registry['leases']
 assert rows(boot/'unload-observer.csv.gz')[0]['error']=='0'
 out.mkdir(parents=True,exist_ok=True);table(out,'results',records)
 return dict(file_calls=calls,private_tables=1,private_table_bytes=int(values[0]['shared_bytes']),copy_control_peak_bytes=int(values[-1]['copy_bytes']),programs_alive_after_view_close=1,programs_alive_after_file_close=0)


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['sdk','kernel-source','kernel-build','image','libbpf','effects-reader','work','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--backend',choices=['native','verified'],required=True)
 p.add_argument('--driver',type=Path);p.add_argument('--image-btf',type=Path);p.add_argument('--pahole',default='pahole')
 p.add_argument('--measure-tables',action='store_true',help='measure memory-device binding tables and a temporary per-file copy control')
 a=p.parse_args()
 if a.backend=='verified' and (not a.driver or not a.image_btf):p.error('verified callbacks require driver and image-btf')
 if a.measure_tables and a.backend!='verified':p.error('table trial requires the verified backend')
 w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 (w/'tmp').mkdir(exist_ok=True);os.environ['TMPDIR']=str(w/'tmp');os.environ['EBPFOS_EFFECTS_CACHE']=str(w/'effects-cache')
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
  return q.stdout
 fixtures=ROOT/'tests/object-views';modules=w/'modules';modules.mkdir(exist_ok=True)
 for name in ['device.c','commands.h']:(modules/name).write_bytes((fixtures/name).read_bytes())
 (modules/'Makefile').write_text('obj-m += rt_object.o\nrt_object-y := device.o\n')
 run('observer-build',['make','-s','-C',a.kernel_source.resolve(),'O='+str(a.kernel_build.resolve()),'LLVM=-18','PAHOLE='+a.pahole,'M='+str(modules),'modules'])
 original=(a.kernel_source/'drivers/char/mem.c').read_text();recipe=a.kernel_build.resolve()/'drivers/char/.mem.o.cmd'
 before='static loff_t null_lseek(struct file *file, loff_t offset, int orig)\n{\n\treturn file->f_pos = 0;\n}'
 if original.count(before)!=1:raise ValueError('Linux null_lseek definition changed')
 base=original.replace(before,before.replace('static loff_t','loff_t'))
 units=[('original',base),('equivalent',base.replace('return file->f_pos = 0;','return (file->f_pos = 0) + 0;',1))]
 if a.measure_tables:units[1]=('seven',base.replace('return file->f_pos = 0;','file->f_pos = 0;\n\treturn 7;',1))
 rejected_write=('field-write',base.replace('file->f_pos = 0','file->f_pos = 17',1))
 if a.backend=='native':
  module,versions,effects=build_versions(source_tree=a.kernel_source.resolve(),build=a.kernel_build.resolve(),recipe=recipe,root='null_lseek',module='rt_file_contexts',units=units,work=w,out=out,run=run,pahole=a.pahole)
  _,extra=compile_units(build=a.kernel_build.resolve(),recipe=recipe,units=[rejected_write],work=w,out=out,run=run);effects+=extra
 else:
  _,effects=compile_units(build=a.kernel_build.resolve(),recipe=recipe,units=units+[rejected_write],work=w,out=out,run=run)
  versions=compile_callbacks(effects=effects[:2],root='null_lseek',driver=a.driver.resolve(),btf=a.image_btf.resolve(),work=w,out=out,run=run,entry_section='iter/task_file',native_file_input=True,native_entry_contracts=True)
 sys.path.insert(0,str(ROOT/'experiments/rt-live'));from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('workload-build',['clang-18','-static','-O2','-Wall','-Wextra','-Werror','-Wno-error=cpp',*includes,'-I'+str(ROOT),fixtures/'context_workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'context-workload'])
 for path,name in [(modules/'rt_object.ko','observer.ko.gz'),(w/'context-workload','context-workload.gz')]:
  (out/name).write_bytes(gzip.compress(path.read_bytes()))
 files=['--file','context-workload='+str(w/'context-workload'),'--file','rt_object.ko='+str(modules/'rt_object.ko')]
 if a.measure_tables:
  run('table-workload-build',['clang-18','-static','-O2','-Wall','-Wextra','-Werror','-Wno-error=cpp',*includes,'-I'+str(ROOT),fixtures/'table_workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'table-workload'])
  files+=['--file','table-workload='+str(w/'table-workload')]
  (out/'table-workload.gz').write_bytes(gzip.compress((w/'table-workload').read_bytes()))
 commands=[dict(op='baseline',function='null_lseek',source=str(effects[0])),dict(op='exec',argv=['/bin/busybox','insmod','/rt_object.ko'])]
 if a.backend=='native':
  commands.append(dict(op='exec',argv=['/bin/busybox','insmod','/rt_file_contexts.ko']));files+=['--file','rt_file_contexts.ko='+str(module/'rt_file_contexts.ko')]
 for name,index in [('field-write',2),('private',1)]:
  binding=dict(function='null_lseek',source_function='null_lseek',source=str(effects[index]))
  if a.backend=='native':binding['replacement']=versions[1]['entries'][0]['target']
  else:binding.update(versions[1]);binding['component_fields']=True
  commands.append(dict(op='prepare',name=name,bindings=[binding],expect_errno=-91 if index==2 else 0,**(dict(module='rt_file_contexts') if a.backend=='native' else {})))
 if a.measure_tables:
  commands += [dict(op='exec',argv=['/table-workload','control'],stdout='/output/tables-global.csv'),dict(op='spawn',id='tables',view='private',argv=['/table-workload','hold'],stdout='/output/tables-private.csv',ready=True),dict(op='close_view',name='private')]
  for count in [64,256,512]:commands.append(dict(op='exec',argv=['/table-workload','phase',str(count)]))
  commands += [dict(op='status',name='private'),dict(op='exec',argv=['/table-workload','stop']),dict(op='join',id='tables')]
 else:
  for name,value in [('private',1),('global',0)]:
   commands.append(dict(op='exec',argv=['/context-workload',str(value)],stdout='/output/contexts-'+name+'.csv',**(dict(view=name) if name!='global' else {})))
  commands.append(dict(op='close_view',name='private'))
 if a.backend=='native':commands.append(dict(op='exec',argv=['/context-workload','unload','rt_file_contexts'],stdout='/output/unload-versions.csv'))
 commands.append(dict(op='status',name='private',release_wait_ms=5000))
 commands.append(dict(op='exec',argv=['/context-workload','unload','rt_object'],stdout='/output/unload-observer.csv'))
 plan=w/'session.json';plan.write_text(json.dumps(dict(commands=commands),indent=2)+'\n')
 for name in ['runtime/process/object_contexts.py','tests/object-views/device.c','tests/object-views/commands.h','tests/object-views/context_workload.c','tests/object-views/table_workload.c']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 run('object-link',[sys.executable,ROOT/'tools/rt.py','object-link','--mode',a.backend+'-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),'--effects-reader',a.effects_reader.resolve(),'--work',w/'link','--out',out/'run',*files])


if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1] in ['report','report-tables']:
  p=argparse.ArgumentParser();p.add_argument('report');p.add_argument('raw',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
  if a.report=='report-tables' and (a.raw/'repeat/run').exists():
   from runtime.measure.measurement import table,table_rows
   first=report_tables(a.raw,a.raw/'extract-first');second=report_tables(a.raw/'repeat',a.raw/'extract-repeat')
   records=[dict(boot=label,**row) for label,directory in [('initial',a.raw/'extract-first'),('repeat',a.raw/'extract-repeat')] for row in table_rows(directory,'results')]
   a.out.mkdir(parents=True,exist_ok=True);table(a.out,'results',records)
   print(json.dumps(dict(boots=2,file_calls=first['file_calls']+second['file_calls'],private_table_bytes=first['private_table_bytes'],copy_control_peak_bytes=second['copy_control_peak_bytes'])))
  else:print(json.dumps((report_tables if a.report=='report-tables' else report)(a.raw,a.out)))
 else:main()
