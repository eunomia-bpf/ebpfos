#!/usr/bin/env python3
"""Short report and one CSV; read completed actual KVM results only."""
import argparse,csv,gzip,hashlib,json,statistics,struct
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
   if k[3]:
    state=bytes.fromhex(value['state']);offset=104*k[2];message=state[offset+40:offset+95]
    words=struct.unpack_from('<8I',state,offset)[:7 if k[2] else 8]
    digest=b''.join(word.to_bytes(4,'big') for word in words).hex()
    oracle=(hashlib.sha224 if k[2] else hashlib.sha256)(message).hexdigest()
    if digest!=oracle:raise ValueError('full-message digest differs from hashlib')
   if value['state']!=original[k]['state'] or len(value['state'])!=432:raise ValueError('complete owned state differs')
  matched+=len(candidate)
  for mode in ('native','compiled'):
   clocks=records(raw,f'{mode}-{repeat}','clock.csv')
   if len(clocks)!=1 or clocks[0]['start']!='hpet' or clocks[0]['end']!='hpet':raise ValueError('inconsistent measurement clock')
   summary=records(raw,f'{mode}-{repeat}','results.csv')
   if len(summary)!=1 or summary[0]['failures']!='0' or summary[0]['full_state_checks']!='1624':raise ValueError('unfinished functional checks')
  for phase in ('base','unchanged','proposal'):
   for algorithm,function in [(0,'sha256_init+sha256_blocks_generic'),(1,'sha224_init+sha256_blocks_generic')]:
    for count in (64,256):
     n=[original[(phase,block,algorithm,count)] for block in range(32)]
     c=[candidate[(phase,block,algorithm,count)] for block in range(32)]
     nm=statistics.median(int(r['inner_ns'])/count for r in n);cm=statistics.median(int(r['inner_ns'])/count for r in c)
     nj=statistics.median(int(r['job_ns']) for r in n);cj=statistics.median(int(r['job_ns']) for r in c)
     price=dict(kind='price',repeat=repeat,phase=phase,function=function,batch=count,samples=32,
       native_ns_per_call=nm,compiled_ns_per_call=cm,native_job_ns=nj,compiled_job_ns=cj,
       job_gain_percent=100*(1-cj/nj),scope='55-byte-message digest; loop, linked dispatch and owned counter included; job also includes test transport and complete-state validation, reference computed before timer')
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
 for metric,value in [('KVM_boots',4),('priced_requests',2304),('complete_state_checks',6496),('matched_native_compiled_states',matched),('complete_digests',1318912),('original_function_calls',2637824),('future_compiled_original_jobs',sum(int(d['future_jobs']) for d in decisions if d['keep']=='0')),('keeps',sum(int(d['keep']) for d in decisions)),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:
  rows.append(dict(kind='count',metric=metric,value=value,scope='four-vCPU/1-GiB aa8331 canonical L1 image; 1M verifier work limit unchanged'))
 for prior in json.loads(gzip.decompress((raw/'prior-costs.json.gz').read_bytes())):
  attempt=Path(prior['raw']);receipt=json.loads(gzip.decompress((attempt/'attempt-clock.json.gz').read_bytes()))
  outcome=receipt.get('failure') or 'completed earlier search run'
  boots=len(list(attempt.glob('*/control.rc.gz')))
  rows.append(dict(kind='earlier_attempt',metric='charged_seconds',value=prior['seconds'],scope=prior['raw']+'; measured elapsed, authoring excluded',outcome=outcome,KVM_boots=boots,source_scope_label=prior['scope']))
  saved=Path(prior['raw'])/'report.csv.gz'
  if saved.exists():
   with gzip.open(saved,'rt') as stream:
    for old in csv.DictReader(stream):
     if old['kind'] in ('price','decision','count','clock_control'):
      old.update(kind='earlier_'+old['kind'],search_run=prior['raw']);rows.append(old)
 rows.append(dict(kind='cost_scope',metric='excluded_costs',value='untimed authoring and historical compiler/source/kernel construction',scope='charged values are measured current prefixes plus filesystem lower bounds, not net research profit'))
 rows.append(dict(kind='count',metric='total_search_KVM_boots',value=4+sum(int(r.get('KVM_boots',0)) for r in rows if r['kind']=='earlier_attempt'),scope='includes excluded clock-change/skew boots and earlier negative-proposal run'))
 rows.append(dict(kind='measurement_scope',metric='charged_cost',value='lower bound',scope='measured prior full attempts plus current host prefix and initial guest clock check; current boot/export tail and untimed authoring excluded'))
 earlier_decisions=[r for r in rows if r['kind']=='earlier_decision']
 all_keeps=sum(int(d['keep']) for d in decisions+earlier_decisions)
 all_decisions=len(decisions+earlier_decisions)
 timed_boots=4+sum(int(r['value']) for r in rows if r['kind']=='earlier_count' and r['metric']=='KVM_boots')
 future_original=sum(int(d['future_jobs']) for d in decisions+earlier_decisions if d['keep']=='0')
 for metric,value in [('priced_search_boots',timed_boots),('search_decisions',all_decisions),('search_keeps',all_keeps),('search_future_compiled_original_jobs',future_original)]:
  rows.append(dict(kind='count',metric=metric,value=value,scope='current and earlier completed search runs; excluded clock boots are separate'))
 fields=list(dict.fromkeys(k for row in rows for k in row))
 with (HERE/'results.csv').open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 q=[p for p in prices if p['phase']=='proposal' and p['batch']==256]
 small=[p for p in prices if p['phase']=='proposal' and p['batch']==64]
 gain=(min(p['job_gain_percent'] for p in q),max(p['job_gain_percent'] for p in q))
 small_gain=(min(p['job_gain_percent'] for p in small),max(p['job_gain_percent'] for p in small))
 body=(min(p['compiled_ns_per_call'] for p in q),max(p['compiled_ns_per_call'] for p in q))
 fees=[int(d['setup_ns'])/1e9 for d in decisions];credit=[float(d['projected_credit_ns'])/1e9 for d in decisions]
 paragraph=(f'Two inlining policies run in {timed_boots} priced KVM boots through one direct-BPF export of three Linux bodies; the latest four validate 6,496 complete states and 1,318,912 SHA-224/256 digests of 55-byte messages, with sampled digests also matching hashlib. '
  f'Latest cost is {body[0]:.3f}–{body[1]:.3f}ns/digest including loop/dispatch/counter/HPET; batch job gain against separate native is {gain[0]:.2f}–{gain[1]:.2f}% at 256 messages and {small_gain[0]:.2f}–{small_gain[1]:.2f}% at 64. '
  f'Kept {all_keeps}/{all_decisions}; {future_original:,} future compiled jobs retain the original. Latest charges are lower bounds of {min(fees):.3f}–{max(fees):.3f}s; projected savings are {min(credit)*1000:.3f}–{max(credit)*1000:.3f}ms. '
  'BPF specializes storage/block count; native keeps generic pointers. Padding, streaming, packaged applications and isolated body/binding costs remain unmeasured. '
  f'[CSV](results.csv) retains limits and charged earlier attempts. Raw `{raw.relative_to(ROOT)}/`; earlier raw runs are listed in CSV.\n')
 (HERE/'analysis.md').write_text(paragraph)
 caption=(f'Hook-free SHA hashing: three original bodies through one linked export; '
          f'256-message digest cost {body[0]:.3f}–{body[1]:.3f}ns including dispatch/counter/loop. '
          f'Batch job gain {gain[0]:.2f}–{gain[1]:.2f}% at 256; {small_gain[0]:.2f}–{small_gain[1]:.2f}% at 64. '
          f'Inlining keeps {all_keeps}/{all_decisions}; {future_original:,} future compiled jobs retain the original. '
          'Packaged applications, streaming hashes, pure body and binding costs remain unmeasured.')
 with (HERE.parent/'CURRENT.csv').open('w',newline='') as stream:
  writer=csv.writer(stream,lineterminator='\n');writer.writerow(['caption','analysis','results'])
  writer.writerow([caption,str((HERE/'analysis.md').relative_to(ROOT)),str((HERE/'results.csv').relative_to(ROOT))])
 (raw/'report-inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(rows=len(rows),matched_states=matched,source=str(Path(__file__).relative_to(ROOT)))).encode()))
 (raw/'report.csv.gz').write_bytes(gzip.compress((HERE/'results.csv').read_bytes()))
 (raw/'analysis.md.gz').write_bytes(gzip.compress(paragraph.encode()))
 print(paragraph)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('raw',type=Path)
 report(parser.parse_args().raw.resolve())
