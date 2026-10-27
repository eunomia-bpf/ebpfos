"""Compare source-edited file callbacks using an unchanged real GNU dd binary."""
import argparse
import csv
import gzip
import json
import os
import statistics
from pathlib import Path
import subprocess
import sys
import time

from runtime.link.pipeline import ROOT
from runtime.link.source_module import build_versions,compile_units


def collect(roots,config,report,out):
 rows=[]
 for root in roots:
  root=root.resolve()
  label=str(root.relative_to(ROOT))if root.is_relative_to(ROOT)else str(root)
  decisions=root/'search-decisions.json.gz'
  if decisions.exists():
   rows.extend(dict(phase='source_effects',tag=row['name'],allowed=int(row['allowed']),
                    reason=row['reason'],errors=0,boot=label)
               for row in json.loads(gzip.decompress(decisions.read_bytes())))
  for directory in sorted(root.glob('run*')):
   if not directory.is_dir():continue
   for path in sorted((directory/'object-link').glob('*.csv.gz')):
    rows.extend(dict(row,boot=label+'/'+directory.name)for row in
     csv.DictReader(gzip.decompress(path.read_bytes()).decode().splitlines())
     if row.get('phase') in ('application','witness'))
 (out/'application-rows.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
 if not report:return rows
 report.mkdir(parents=True,exist_ok=True)
 fields=['boot','phase','tag','round','jobs','block_bytes','blocks_per_job','begin_ns','end_ns','user_us','system_us','calls','expected','errors','allowed','reason']
 pairs={}
 for row in rows:
  if int(row['errors']):raise RuntimeError('observed workload error; no benefit verdict')
  if row['phase']=='application':
   members=pairs.setdefault((row['boot'],row['round']),{})
   if row['tag']in members:raise RuntimeError('duplicate application group in one boot/round')
   members[row['tag']]=row
 ratios={}
 for (boot,round_id),members in pairs.items():
  choices=[pair for pair in config['comparisons']if set(pair)==set(members)]
  if len(choices)!=1:raise RuntimeError('missing or ambiguous comparison group')
  first,second=choices[0];left,right=members[first],members[second]
  for field in ['jobs','block_bytes','blocks_per_job']:
   if left[field]!=right[field]:raise RuntimeError('different application work in paired groups')
  if min(int(left['end_ns']),int(right['end_ns']))<=max(int(left['begin_ns']),int(right['begin_ns'])):
   raise RuntimeError('comparison groups did not overlap')
  ratio=(int(right['end_ns'])-int(right['begin_ns']))/(int(left['end_ns'])-int(left['begin_ns']))
  ratios.setdefault((first,second,int(left['block_bytes']),int(left['jobs']),boot),[]).append(ratio)
 medians={}
 for (first,second,block,jobs,boot),values in ratios.items():
  medians.setdefault((first,second,block,jobs),[]).append(statistics.median(values))
 descriptions=[];controls=[];single=[]
 for (first,second,block,jobs),values in sorted(medians.items()):
  if (first,second,jobs)==('native','candidate',2):
   descriptions.append(f'{block}-byte blocks: {statistics.median(values):.3f}× native time')
  if (first,second,jobs)==('native','same',2):controls.extend(values)
  if (first,second,jobs)==('same','candidate',1):single.extend(values)
 with (report/'results.csv').open('w')as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 (out/'paired-medians.json.gz').write_bytes(gzip.compress(json.dumps([dict(first=k[0],second=k[1],block=k[2],jobs=k[3],boot_medians=v)for k,v in medians.items()]).encode()))
 (report/'analysis.md').write_text('An agent-proposed Linux null_lseek policy skips its position reset on positive relative seeks. '
  'Source-check verdicts belong to their retained reader and run; historical timing does not establish admission under newer tools. Native code remains trusted, with no verifier or guard-fault rollback claim. '
  'Two GNU dd workers share a fresh /dev/null output description per group, opened and bound before timing; concurrent peers keep native operations. '
  +' '.join(descriptions)+'. '+(f'Unchanged private-body controls span {min(controls):.3f}–{max(controls):.3f}× native. 'if controls else '')
  +(f'One-worker candidate/same controls span {min(single):.3f}–{max(single):.3f}×. 'if single else '')
  +'Times cover the application, with CPU assignment and launch order reversed across paired rounds; net search profit and isolated call cost remain open. '
  +'Raw '+', '.join('`'+str(root.relative_to(ROOT)if root.is_relative_to(ROOT)else root)+'/'+'`'for root in roots)+'; [CSV](results.csv).\n')
 return rows


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['config','kernel-source','kernel-build','sdk','libbpf','image','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--pahole',default='pahole')
 p.add_argument('--effects-reader',type=Path,help='retained shared U reader; gzip archives are restored on step scratch')
 p.add_argument('--reuse-build',action='store_true',help='reuse this run’s retained source/native module build')
 p.add_argument('--build-work',type=Path,help='borrow a completed native build for a separate control run')
 p.add_argument('--boots',type=int)
 p.add_argument('--first-boot',type=int,default=0)
 p.add_argument('--report',type=Path)
 p.add_argument('--collect-only',action='store_true')
 p.add_argument('--extra-results',type=Path,action='append',default=[])
 p.add_argument('--through',choices=['preflight','run'],default='run')
 a=p.parse_args();config=json.loads(a.config.read_text());work=a.work.resolve();out=a.out.resolve()
 work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 (work/'tmp').mkdir(exist_ok=True)
 os.environ['TMPDIR']=str(work/'tmp');os.environ['EBPFOS_EFFECTS_CACHE']=str(work/'effects-cache')
 if a.collect_only:return collect([out,*a.extra_results],config,a.report,out)
 for name in ['image','effects_reader']:
  source=getattr(a,name)
  if source is not None and source.suffix=='.gz':
   restored=work/name;restored.write_bytes(gzip.decompress(source.read_bytes()));restored.chmod(0o755)
   setattr(a,name,restored)
 def run(label,argv,cwd=None):
  argv=list(map(str,argv));begin=time.monotonic_ns();r=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=r.returncode,elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+r.stdout+r.stderr))
  r.check_returncode();return r.stdout
 source=a.kernel_source.resolve()/config['translation_unit'];text=source.read_text()
 reader=a.effects_reader.resolve()if a.effects_reader else work/'source-effects'
 if not a.effects_reader:run('source-reader-build',['python3', ROOT/'tools/compiler.py', 'effects', 'build',reader])
 (out/'effects-reader.gz').write_bytes(gzip.compress(reader.read_bytes()))
 before=config['before'];assert text.count(before)==1
 # Source edits are explicit inputs, not an IR or compiler transformation.
 units=[]
 for name,body in [('original',before),('marker',config['marker']),('candidate',config['candidate'])]:
  units.append((name,text.replace(before,body).replace('static loff_t null_lseek(','loff_t null_lseek(')))
 if not a.reuse_build and config.get('proposals'):
  proposals=[('search_original',units[0][1])]
  for proposal in config['proposals']:
   proposals.append(('search_'+proposal['name'],text.replace(before,proposal['body']).replace('static loff_t null_lseek(','loff_t null_lseek(')))
  _,inputs=compile_units(build=a.kernel_build.resolve(),recipe=a.kernel_build.resolve()/config['recipe'],
   units=proposals,work=work,out=out,run=run)
  from tools.componentizer.effects.contract import compare
  analyzed=[]
  for index,ir in enumerate(inputs):
   destination=work/('search-effects-'+str(index)+'.json')
   run('search-effects-'+str(index),[reader,'--input',ir,'--function',config['function'],
       '--shared-state','--linux-primitives','--output',destination])
   analyzed.append(json.loads(destination.read_text()))
   (out/(destination.name+'.gz')).write_bytes(gzip.compress(destination.read_bytes()))
  decisions=[]
  for index,proposal in enumerate(config['proposals'],1):
   verdict=compare(analyzed[0],analyzed[index])
   decisions.append(dict(name=proposal['name'],**verdict))
  (out/'search-decisions.json.gz').write_bytes(gzip.compress(json.dumps(decisions).encode()))
  selected=next(proposal for proposal in config['proposals']if proposal['body']==config['candidate'])
  if not next(decision for decision in decisions if decision['name']==selected['name'])['allowed']:
   raise RuntimeError('selected proposal refused by source preflight')
  if a.through=='preflight':
   print(json.dumps(dict(proposals=len(decisions),accepted=sum(row['allowed']for row in decisions),kvm_runs=0)))
   return
 if a.reuse_build:
  built=a.build_work.resolve()if a.build_work else work
  for name,body in units:assert (built/(name+'.c')).read_text()==body
  module=built/'versions';versions=json.loads((module/'versions.json').read_text())['versions']
  effects=[built/(name+'.bc')for name in ['original','marker','candidate']]
 else:
  module,versions,effects=build_versions(source_tree=a.kernel_source.resolve(),build=a.kernel_build.resolve(),
   recipe=a.kernel_build.resolve()/config['recipe'],root=config['function'],module='wk_file_evolution',
   units=units,work=work,out=out,run=run,pahole=a.pahole)
  run('workload-build',['clang-18','-static','-O2','-Wall','-Wextra','-Werror',
   ROOT/'tests/file-evolution/dd_workload.c','-o',work/'dd-workload'])
 commands=[dict(op='baseline',function=config['function'],source=str(effects[0])),
  dict(op='exec',argv=['/bin/busybox','insmod','/wk_file_evolution.ko'])]
 for index,name in [(0,'same'),(1,'marker'),(2,'candidate')]:
  commands.append(dict(op='prepare',name=name,module='wk_file_evolution',bindings=[dict(
   function=config['function'],source_function=config['function'],source=str(effects[index]),
   replacement=versions[index]['entries'][0]['target'])]))
 commands.extend([dict(op='exec',argv=['/dd-workload','witness','0'],stdout='/output/native-witness.csv'),
  dict(op='exec',view='marker',argv=['/dd-workload','witness','7'],stdout='/output/marker-witness.csv'),
  dict(op='exec',view='candidate',argv=['/dd-workload','witness','0'],stdout='/output/candidate-witness.csv'),
  dict(op='exec',argv=['/dd-workload','witness','0'],stdout='/output/peer-witness.csv')])
 for group in ['native','candidate']:
  command=dict(op='exec',argv=['/dd-workload','trace',group])
  if group=='candidate':command['view']='candidate'
  commands.append(command)
 for sample,block in enumerate(config['blocks']):
  for repeat in range(config['rounds']):
   for pair,groups in enumerate(config.get('comparisons',[['native','candidate']])):
    tag=str(pair)+'-'+str(sample)+'-'+str(repeat)
    for group in (groups if repeat%2==0 else list(reversed(groups))):
     first=0 if (group==groups[0])==(repeat%2==0)else 2
     command=dict(op='spawn',id=group+'-'+tag,ready=True,
      argv=['/dd-workload','bench',group,tag,str(config.get('jobs',2)),str(first),str(block),str(config['count'])],
      stdout='/output/'+group+'-'+tag+'.csv')
     if group!='native':command['view']=group
     commands.append(command)
    commands.append(dict(op='exec',argv=['/bin/busybox','touch','/output/go-'+tag]))
    for group in groups:commands.append(dict(op='join',id=group+'-'+tag))
 plan=work/'plan.json';plan.write_text(json.dumps(dict(commands=commands),indent=2)+'\n')
 for name in ['runtime/process/file_evolution.py','tests/file-evolution/dd_workload.c']:
  (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
 (out/'config.json.gz').write_bytes(gzip.compress(a.config.read_bytes()))
 launch=[sys.executable,ROOT/'tools/rt.py','object-link','--mode','native-comparison',
  '--plan',plan,'--sdk',a.sdk.resolve(),'--libbpf',a.libbpf.resolve(),'--image',a.image.resolve(),
  '--effects-reader',reader,
  '--work',work/'link','--out',out/'run','--file','dd-workload='+str((built if a.reuse_build else work)/'dd-workload'),
  '--file','wk_file_evolution.ko='+str(module/'wk_file_evolution.ko'),
  '--file','gnu-dd=/usr/bin/dd','--file','libc.so.6=/lib/x86_64-linux-gnu/libc.so.6',
  '--file','ld-linux-x86-64.so.2=/lib64/ld-linux-x86-64.so.2', '--file','strace=/usr/bin/strace']
 for name in ['libunwind-ptrace.so.0','libunwind-x86_64.so.8','libunwind.so.8','liblzma.so.5']:
  launch+=['--file',name+'=/lib/x86_64-linux-gnu/'+name]
 for boot in range(a.first_boot,a.first_boot+(a.boots if a.boots is not None else config.get('boots',1))):
  argv=list(launch)
  argv[argv.index('--work')+1]=work/('link-'+str(boot))
  argv[argv.index('--out')+1]=out/('run-'+str(boot))
  run('object-link-'+str(boot),argv)
 if config.get('single_control',False):
  control=dict(config,jobs=1,blocks=[64,4096],comparisons=[['same','candidate']],single_control=False)
  control_config=work/'single-config.json';control_config.write_text(json.dumps(control,indent=2)+'\n')
  argv=[sys.executable,'-m','runtime.process.file_evolution','--config',control_config,'--reuse-build',
        '--build-work',work,'--work',work/'single','--out',out/'single','--boots','1']
  for name in ['kernel_source','kernel_build','sdk','libbpf','image','pahole']:
   argv+=['--'+name.replace('_','-'),getattr(a,name)]
  argv+=['--effects-reader',reader]
  run('single-control',argv)
  a.extra_results.append(out/'single')
 rows=collect([out,*a.extra_results],config,a.report,out)
 print(json.dumps(dict(rows=len(rows),mode='native-comparison',memory_safety_proof=False)))


if __name__=='__main__':main()
