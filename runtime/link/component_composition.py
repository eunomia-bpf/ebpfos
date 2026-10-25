"""Compose native file policy and verified callbacks, then run real applications."""
import argparse,gzip,json,os,subprocess,sys,tempfile
from pathlib import Path
from runtime.link.pipeline import ROOT
from runtime.link.source_module import build_versions,compile_units,compile_callbacks

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['config','sdk','kernel-source','kernel-build','image','libbpf','effects-reader','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',default='pahole');p.add_argument('--reuse-build',action='store_true')
 p.add_argument('--policy-backend',choices=['native','verified'],default='native')
 p.add_argument('--driver',type=Path);p.add_argument('--image-btf',type=Path)
 a=p.parse_args();config=json.loads(a.config.read_text())
 if a.policy_backend=='verified' and (a.reuse_build or not a.driver or not a.image_btf):p.error('verified policy requires driver/image-btf and source compilation')
 w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 (w/'tmp').mkdir(exist_ok=True);os.environ['TMPDIR']=str(w/'tmp');os.environ['EBPFOS_EFFECTS_CACHE']=str(w/'effects-cache')
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  q.check_returncode();return q.stdout
 def artifact(label,path):
  path=Path(path);target=w/label;target.write_bytes(gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes());target.chmod(0o755)
  (out/(label+'.gz')).write_bytes(gzip.compress(target.read_bytes()));return target
 image=artifact('image',a.image);reader=artifact('reader',a.effects_reader)
 text=(a.kernel_source/'drivers/char/mem.c').read_text();before='return file->f_pos = 0;'
 assert text.count(before)==1
 original=text.replace('static loff_t null_lseek(','loff_t null_lseek(').replace('static ssize_t write_null(','ssize_t write_null(')
 policy=original.replace(before,config['policy'])
 write='ssize_t write_null(struct file *file, const char __user *buf,\n\t\t\t  size_t count, loff_t *ppos)\n{\n\treturn count;\n}'
 assert policy.count(write)==1
 policy=policy.replace(write,write.replace('return count;','return -EIO;'))
 if a.policy_backend=='verified':
  _,effects=compile_units(build=a.kernel_build.resolve(),recipe=a.kernel_build.resolve()/'drivers/char/.mem.o.cmd',units=[('original',original),('policy',policy)],work=w,out=out,run=run)
  driver=artifact('driver',a.driver);image_btf=artifact('image-btf',a.image_btf)
  policies=compile_callbacks(effects=effects,root='null_lseek',driver=driver,btf=image_btf,work=w,out=out,run=run,entry_section='iter/task_file',native_file_input=True,native_entry_contracts=True)
  io=compile_callbacks(effects=[effects[1]],root='write_null',driver=driver,btf=image_btf,work=w,out=out,run=run,entry_section='iter/task_file',prefix_name='io')[0]
 elif a.reuse_build:
  assert (w/'original.c').read_text()==original and (w/'policy.c').read_text()==policy
  module=w/'versions';versions=json.loads((module/'versions.json').read_text())['versions'];effects=[w/'original.bc',w/'policy.bc']
 else:module,versions,effects=build_versions(source_tree=a.kernel_source.resolve(),build=a.kernel_build.resolve(),recipe=a.kernel_build.resolve()/'drivers/char/.mem.o.cmd',root=['null_lseek','write_null'],module='rt_file_component',units=[('original',original),('policy',policy)],work=w,out=out,run=run,pahole=a.pahole)
 if a.policy_backend=='native':targets=[{entry['source']:entry['target'] for entry in version['entries']} for version in versions]
 good={key:artifact('good-'+key,value) if key in ['object','source'] else value for key,value in config['verified_good'].items()}
 fault={key:artifact('fault-'+key,value) if key in ['object','source'] else value for key,value in config['verified_fault'].items()}
 if a.policy_backend=='verified':good=dict(io,source=effects[1])
 sys.path.insert(0,str(ROOT/'experiments/rt-live'));from entry_build import sdk_includes
 includes=sdk_includes(a.sdk.resolve(),w,run)
 run('component-workload',['clang-18','-static','-O2','-Wall','-Wextra','-Werror','-Wno-error=cpp',*includes,'-I'+str(ROOT),ROOT/'tests/object-views/component_workload.c',a.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',w/'component-workload'])
 run('dd-workload',['clang-18','-static','-O2','-Wall','-Wextra','-Werror',ROOT/'tests/file-evolution/dd_workload.c','-o',w/'dd-workload'])
 commands=[dict(op='baseline',function=root,source=str(effects[0])) for root in ['null_lseek','write_null']]
 if a.policy_backend=='native':commands.append(dict(op='exec',argv=['/bin/busybox','insmod','/rt_file_component.ko']))
 for name,index,roots in [('same',0,['null_lseek']),('base',1,['null_lseek','write_null'])]:
  bindings=[]
  for root in roots:
   binding=dict(function=root,source_function=root,source=str(effects[index]))
   if a.policy_backend=='native':binding['replacement']=targets[index][root]
   else:binding.update(policies[index] if root=='null_lseek' else io);binding['component_fields']=root=='null_lseek'
   bindings.append(binding)
  commands.append(dict(op='prepare',name=name,backend=a.policy_backend,bindings=bindings,**(dict(module='rt_file_component') if a.policy_backend=='native' else {})))
 for name,member in [('good-code',good),('fault-code',fault)]:commands.append(dict(op='prepare',name=name,backend='verified',bindings=[dict(function='write_null',source_function='write_null',**{k:str(v) for k,v in member.items()})]))
 commands.append(dict(op='compose',name='duplicate',base='base',imports=[dict(function='write_null',view='good-code')]*2,expect_errno=-76))
 for name,source in [('candidate','good-code'),('fault','fault-code')]:commands.append(dict(op='compose',name=name,base='base',imports=[dict(function='write_null',view=source)]))
 for name in ['base','good-code','fault-code']:commands.append(dict(op='close_view',name=name))
 if a.policy_backend=='verified':commands.append(dict(op='status',name='base'))
 for group in ['native','candidate']:
  command=dict(op='exec',argv=['/dd-workload','trace',group]);
  if group!='native':command['view']=group
  commands.append(command)
 for jobs,blocks,comparisons in [(2,config['blocks'],[['native','same'],['native','candidate']]),(1,[64,4096],[['same','candidate']])]:
  for block in blocks:
   for repeat in range(config['rounds']):
    for pair,groups in enumerate(comparisons):
     tag=f'{jobs}-{block}-{repeat}-{pair}'
     for group in groups if repeat%2==0 else list(reversed(groups)):
      first=0 if (group==groups[0])==(repeat%2==0) else 2
      command=dict(op='spawn',id=group+'-'+tag,ready=True,argv=['/dd-workload','bench',group,tag,str(jobs),str(first),str(block),str(config['count'])],stdout='/output/'+group+'-'+tag+'.csv')
      if group!='native':command['view']=group
      commands.append(command)
     commands.append(dict(op='exec',argv=['/bin/busybox','touch','/output/go-'+tag]))
     for group in groups:commands.append(dict(op='join',id=group+'-'+tag))
 commands += [dict(op='close_view',name='same'),dict(op='compose',name='same',base='candidate',imports=[dict(function='write_null',view='fault')]),dict(op='status',name='same'),dict(op='close_view',name='same')]
 for tag in ['candidate','fault']:commands.append(dict(op='spawn',id=tag,view=tag,ready=True,argv=['/component-workload','hold',tag],stdout='/output/held-'+tag+'.csv'))
 for name in ['candidate','fault']:commands.append(dict(op='close_view',name=name))
 for phase in ['before','fault','after']:commands.append(dict(op='exec',argv=['/component-workload','drive',phase],stdout='/output/drive-'+phase+'.csv'))
 for name in ['candidate','fault']:commands.append(dict(op='status',name=name))
 if a.policy_backend=='native':commands.append(dict(op='exec',argv=['/component-workload','unload','-11'],stdout='/output/pinned.csv'))
 commands += [dict(op='exec',argv=['/component-workload','stop']),dict(op='join',id='fault'),dict(op='join',id='candidate')]
 for name in ['fault','candidate']:commands.append(dict(op='status',name=name,release_wait_ms=5000))
 if a.policy_backend=='native':
  commands.append(dict(op='exec',argv=['/component-workload','unload','0'],stdout='/output/unload.csv'))
  for name in ['fault','candidate']:commands.append(dict(op='status',name=name,release_wait_ms=5000))
 plan=w/'plan.json';plan.write_text(json.dumps(dict(commands=commands),indent=2)+'\n')
 for name in ['runtime/link/component_composition.py','tests/object-views/component_workload.c','tests/file-evolution/dd_workload.c']:(out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 (out/'config.json.gz').write_bytes(gzip.compress(a.config.read_bytes()))
 link_work=Path(tempfile.mkdtemp(prefix='link-',dir=w))
 launch=[sys.executable,ROOT/'tools/rt.py','object-link','--mode','mixed-comparison' if a.policy_backend=='native' else 'verified-comparison','--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',image,'--effects-reader',reader,'--work',link_work,'--out',out/'run']
 files={'component-workload':w/'component-workload','dd-workload':w/'dd-workload','gnu-dd':Path('/usr/bin/dd'),'strace':Path('/usr/bin/strace'),'libc.so.6':Path('/lib/x86_64-linux-gnu/libc.so.6'),'ld-linux-x86-64.so.2':Path('/lib64/ld-linux-x86-64.so.2'),**{name:Path('/lib/x86_64-linux-gnu')/name for name in ['libunwind-ptrace.so.0','libunwind-x86_64.so.8','libunwind.so.8','liblzma.so.5']}}
 if a.policy_backend=='native':files['rt_file_component.ko']=module/'rt_file_component.ko'
 for name,path in files.items():launch+=['--file',name+'='+str(path)]
 run('object-link',launch)

if __name__=='__main__':main()
