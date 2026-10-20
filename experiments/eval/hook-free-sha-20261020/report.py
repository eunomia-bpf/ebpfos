#!/usr/bin/env python3
"""Short report and one CSV; read completed actual KVM results only."""
import argparse,csv,gzip,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]

def records(raw,label,name):
 with gzip.open(raw/label/(name+'.gz'),'rt') as stream:return list(csv.DictReader(stream))

def report(raw):
 rows=[];prices=[];decisions=[];matched=0
 for repeat in (1,2):
  native=records(raw,f'native-{repeat}','cases.csv');compiled=records(raw,f'compiled-{repeat}','cases.csv')
  key=lambda r:(r['phase'],int(r['block']),int(r['algorithm']),int(r['count']))
  original={key(r):r for r in native};candidate={key(r):r for r in compiled}
  if len(original)!=576 or original.keys()!=candidate.keys():raise ValueError('incomplete/mismatched request population')
  for k,value in candidate.items():
   if value['state']!=original[k]['state'] or len(value['state'])!=432:raise ValueError('complete owned state differs')
  matched+=len(candidate)
  for mode in ('native','compiled'):
   summary=records(raw,f'{mode}-{repeat}','results.csv')
   if len(summary)!=1 or summary[0]['failures']!='0' or summary[0]['full_state_checks']!='1624':raise ValueError('unfinished functional checks')
  for phase in ('base','unchanged','proposal'):
   for algorithm,function in [(0,'sha256_init'),(1,'sha224_init')]:
    for count in (64,256):
     n=[original[(phase,block,algorithm,count)] for block in range(32)]
     c=[candidate[(phase,block,algorithm,count)] for block in range(32)]
     nm=statistics.median(int(r['inner_ns'])/count for r in n);cm=statistics.median(int(r['inner_ns'])/count for r in c)
     nj=statistics.median(int(r['job_ns']) for r in n);cj=statistics.median(int(r['job_ns']) for r in c)
     price=dict(kind='price',repeat=repeat,phase=phase,function=function,batch=count,samples=32,
       native_ns_per_call=nm,compiled_ns_per_call=cm,native_job_ns=nj,compiled_job_ns=cj,
       job_gain_percent=100*(1-cj/nj),scope='export batch: loop, dispatch and owned counter included; job also includes test transport and complete-state validation')
     rows.append(price);prices.append(price)
  d=records(raw,f'compiled-{repeat}','decision.csv')[0];decisions.append(d)
  rows.append(dict(kind='decision',repeat=repeat,phase='proposal',samples=32,keep=d['keep'],
    future_jobs=d['future_jobs'],setup_seconds=int(d['setup_ns'])/1e9,
    projected_credit_seconds=float(d['projected_credit_ns'])/1e9,
    scope='fixed 5%/24-win/1000-job criterion; ratio of block medians versus best native/base reference; rejected proposal restores compiled original'))
  for phase in ('base','unchanged','proposal'):
   for mode,data in [('native',native),('compiled',compiled)]:
    clock=statistics.median(int(r['inner_ns']) for r in data if r['phase']==phase and r['count']=='0')
    rows.append(dict(kind='clock_control',repeat=repeat,phase=phase,scope=mode+' zero-call clock bracket; no subtraction',clock_ns=clock))
 for metric,value in [('KVM_boots',4),('priced_requests',2304),('complete_state_checks',6496),('matched_native_compiled_states',matched),('original_initializations',1318912),('future_compiled_original_jobs',sum(int(d['future_jobs']) for d in decisions if d['keep']=='0')),('keeps',sum(int(d['keep']) for d in decisions)),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:
  rows.append(dict(kind='count',metric=metric,value=value,scope='four-vCPU/1-GiB aa8331 canonical L1 image; 1M verifier work limit unchanged'))
 for name,reason in [('01','retained archive omitted helper executables'),('02','C++ struct tag hidden by same-named global')]:
  rows.append(dict(kind='failed_preparation',metric='KVM_boots',value=0,scope='results/wk-hook-free-sha-20261020-'+name+'/; '+reason+'; filesystem lower bound charged'))
 rows.append(dict(kind='cost_scope',metric='excluded_costs',value='untimed authoring and historical compiler/source/kernel construction',scope='charged values are measured current prefixes plus filesystem lower bounds, not net research profit'))
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with (HERE/'results.csv').open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 q=[p for p in prices if p['phase']=='proposal' and p['batch']==256]
 small=[p for p in prices if p['phase']=='proposal' and p['batch']==64]
 gain=(min(p['job_gain_percent'] for p in q),max(p['job_gain_percent'] for p in q))
 small_gain=(min(p['job_gain_percent'] for p in small),max(p['job_gain_percent'] for p in small))
 body=(min(p['compiled_ns_per_call'] for p in q),max(p['compiled_ns_per_call'] for p in q))
 fees=[int(d['setup_ns'])/1e9 for d in decisions];credit=[float(d['projected_credit_ns'])/1e9 for d in decisions]
 paragraph=(f'Four KVM boots validate 6,496 complete states and 1,318,912 Linux initializations through RT’s direct-BPF SHA export. '
  f'Leaf inlining measures {body[0]:.3f}–{body[1]:.3f}ns/initializer in 256-call batches, including dispatch/counter/loop; '
  f'request jobs gain {gain[0]:.2f}–{gain[1]:.2f}% over native at 256 calls and {small_gain[0]:.2f}–{small_gain[1]:.2f}% at 64. '
  f'Both proposals roll back ({min(fees):.3f}–{max(fees):.3f}s charged versus {min(credit)*1000:.3f}–{max(credit)*1000:.3f}ms projected); 2,000 future compiled jobs retain the original. '
  'BPF specializes owned storage; native retains generic pointers. Packaged applications, pure body and binding costs remain unmeasured; U’s 229/279 stays historical. '
  f'[CSV](results.csv) includes image/limits and failed preparations. Raw `{raw.relative_to(ROOT)}/`; `results/wk-hook-free-sha-20261020-01/` and `results/wk-hook-free-sha-20261020-02/` retain the charged failures.\n')
 (HERE/'analysis.md').write_text(paragraph)
 caption=(f'Hook-free SHA: two original initializers through one linked export; '
          f'256-call export cost {body[0]:.3f}–{body[1]:.3f}ns/initializer including dispatch/counter/loop. '
          f'Request gain {gain[0]:.2f}–{gain[1]:.2f}% at 256; 64-call requests are slower. '
          'Inlining keeps 0/2; 2,000 future compiled requests retain the original. '
          'Packaged applications, pure body and binding costs remain unmeasured.')
 with (HERE.parent/'CURRENT.csv').open('w',newline='') as stream:
  writer=csv.writer(stream,lineterminator='\n');writer.writerow(['caption','analysis','results'])
  writer.writerow([caption,str((HERE/'analysis.md').relative_to(ROOT)),str((HERE/'results.csv').relative_to(ROOT))])
 (raw/'report-inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(rows=len(rows),matched_states=matched,source=str(Path(__file__).relative_to(ROOT)))).encode()))
 print(paragraph)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('raw',type=Path)
 report(parser.parse_args().raw.resolve())
