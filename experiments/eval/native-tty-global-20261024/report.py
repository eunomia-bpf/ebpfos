#!/usr/bin/env python3
"""Extract global native/livepatch behavior and costs from actual guest receipts."""
import argparse,csv,gzip,io,json,random,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def render(builds,runs,out):
 rows=[];totals=dict(KVM_attempts=0,ioctl_pairs=0,case_rows=0,worker_jobs=0,native_switches=0,livepatch_switches=0);summaries={};images=[]
 def add(kind,backend,number,phase,source,**kw):rows.append(dict(kind=kind,backend=backend,run=number,phase=phase,source=str(source),**kw))
 protocol=record(builds[-1]/'protocol.json.gz')
 for key in ['upstream','stable']:add('fix','all','all','historical source replay',builds[-1]/'protocol.json.gz',metric=key,value=protocol[key])
 for i,raw in enumerate(builds,1):
  meta=record(raw/'build-exit.json.gz');add('build','native',i,'image',raw,metric='returncode',value=meta['returncode'],elapsed_ns=meta['elapsed_ns'])
 for number,raw in enumerate(runs,1):
  exit=record(raw/'runner-exit.json.gz');add('runner','native',number,'parent',raw,metric='returncode',value=exit['returncode'],elapsed_ns=exit['elapsed_ns'])
  for backend,base,label in [('native',raw,'native-link'),('livepatch',raw/'livepatch','livepatch')]:
   meta=base/(label+'-command.json.gz')
   if not meta.exists():continue
   command=record(meta);assert '-enable-kvm'in command['argv'];totals['KVM_attempts']+=1;images.append(command['image_sha256']);add('guest',backend,number,label,meta,metric='image_sha256',value=command['image_sha256'])
   folder=base/label
   for p in sorted(folder.glob('*.csv.gz')):
    data=table(p);phase=p.name.removesuffix('.csv.gz')
    if not data:continue
    if'mismatches'in data[0]:
     for x in data:add('case',backend,number,phase,p,**x);totals['case_rows']+=1;totals['ioctl_pairs']+=int(x['repeats'])
    elif'child_pid'in data[0]:
     assert len(data)==1;add('job',backend,number,phase,p,**data[0]);totals['worker_jobs']+=1
    elif p.name=='native-switches.csv.gz':
     for x in data:add('switch',backend,number,x['operation'],p,**x);totals['native_switches']+=1
    elif'operation'in data[0]:
     for x in data:add('switch',backend,number,phase,p,**x);totals['livepatch_switches']+=1
   protocol=record(base/'protocol.json.gz')
   if protocol['cycles']!=8:continue
   for metric,field in [('child_CPU','cpu_ns'),('sum_worker_elapsed','wall_ns')]:
    ratios=[]
    for cycle in range(8):
     phase=f'c{cycle:02d}';other='linked'if backend=='native'else'livepatch'
     original=sum(int(table(folder/(phase+'-native-'+group+'-job.csv.gz'))[0][field])for group in ['old','fixed']);changed=sum(int(table(folder/(phase+'-'+other+'-'+group+'-job.csv.gz'))[0][field])for group in ['old','fixed']);assert original>0;ratio=changed/original;ratios.append(ratio)
     add('paired_cycle',backend,number,phase,folder,metric=metric+'_ratio',value=ratio,original=original,changed=changed)
    rng=random.Random(0x574B474C4F42);samples=sorted(statistics.median(rng.choices(ratios,k=8))for _ in range(20000));values=dict(median=statistics.median(ratios),low=samples[499],high=samples[19499]);summaries[(backend,number,metric)]=values
    for name,value in values.items():add('summary',backend,number,'eight cycles',folder,metric=metric+'_ratio_'+name,value=value)
 for metric,value in totals.items():add('scope','all','all','total',runs[-1],metric=metric,value=value)
 for metric,value in [('per_process_versions_installed',0),('new_function_prices',0),('new_agent_decisions',0),('new_credit_ns',0)]:add('scope','all','all','total',runs[-1],metric=metric,value=value)
 assert len(set(images))<=1,'comparison changed kernels'
 fields=['kind','backend','run','phase','metric','value','source']+sorted(set().union(*(x.keys()for x in rows))-{'kind','backend','run','phase','metric','value','source'});s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);assert len(s.getvalue().encode())<=1_000_000
 before=[x for x in rows if x['kind']=='case'and x['phase'].startswith('before-')];bad=sum(int(x['mismatches'])for x in before);requests=sum(int(x['repeats'])for x in before)
 fixed=[x for x in rows if x['kind']=='case'and not x['phase'].startswith('before-')];fixed_bad=sum(int(x['mismatches'])for x in fixed)
 native=[v['median']for (backend,number,metric),v in summaries.items()if backend=='native'and metric=='child_CPU'];livepatch=[v['median']for (backend,number,metric),v in summaries.items()if backend=='livepatch'and metric=='child_CPU']
 priced=''
 if native and livepatch:priced=f" Eight-cycle guest medians span {min(native):.4f}–{max(native):.4f}× native child CPU for native binding and {min(livepatch):.4f}–{max(livepatch):.4f}× for livepatch (per-guest cycle intervals in CSV); backend order reverses on repetition."
 intervals=[v for (backend,number,metric),v in summaries.items()if metric=='child_CPU']
 if intervals and all(v['low']<=1.0<=v['high']for v in intervals):priced+=' All per-guest CPU intervals include 1.0, leaving added cost unresolved.'
 native_times=[int(x['wall_ns'])for x in rows if x['kind']=='switch'and x['backend']=='native'and x['from']!=x['to']and x['operation']not in ['prepare','close']]
 klp_times=[int(x['completion_ns'])for x in rows if x['kind']=='switch'and x['backend']=='livepatch'and x['operation']=='install']
 timing=f" Prepared native publication spans {min(native_times)/1e6:.1f}–{max(native_times)/1e6:.1f} ms; livepatch load-to-consistency completion spans {min(klp_times)/1e6:.1f}–{max(klp_times)/1e6:.1f} ms."if native_times and klp_times else''
 paragraph=f"The historical TTY stable-fix replay (`49c90d012ab4`, rebased source) now runs through global native binding and livepatch on the same image: before versions misencode {bad:,}/{requests:,} input speeds; fixed/native/restored checks have {fixed_bad} mismatches.{priced}{timing} Both mechanisms change both process groups. Native versions are trusted built-in Linux C and require the comparison image build; publication excludes that build/journal preparation and permits old frames to finish, whereas livepatch includes module loading and consistency transition. The CSV retains {totals['KVM_attempts']} KVM boots, {totals['ioctl_pairs']:,} ioctl pairs, {totals['worker_jobs']} worker receipts and {len(builds)} build receipts ({sum(record(p/'build-exit.json.gz')['returncode']!=0 for p in builds)} failed). CPU covers fork/exec TTY workers. No per-process trial, new agent benefit or individual function price; private kernel text pages are dropped. [CSV](results.csv)."

 out.mkdir(parents=True,exist_ok=True);(out/'analysis.md').write_text(paragraph+'\n');(out/'results.csv').write_text(s.getvalue())
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build',type=Path,action='append',required=True);p.add_argument('--run',type=Path,action='append',required=True);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();render(a.build,a.run,a.out)
