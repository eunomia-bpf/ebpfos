#!/usr/bin/env python3
"""Keep fixture controls, real admissions and inclusive prices distinct."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def native_checks(data):
 rows=list(csv.DictReader(io.StringIO(data.decode())));mask=(1<<32)-1
 def expected(seed):
  target=(((seed>>1)&3)%3+(seed&1))%3;source=((seed>>3)&3)%3;copied=((seed>>9)&3)%3
  if target==0 and source!=0:return not((seed&32)and(seed&256))and not((seed&64)and copied and(seed&2048))
  if target!=0 and source==0:return not(seed&128)
  return target==source
 for r in rows:
  wanted=int(expected(int(r['seed'])))if r['kind']=='boundary'else sum(int(expected((int(r['seed'])+i*1664525)&mask))for i in range(int(r['count'])))
  if int(r['result'])!=wanted or r['unchanged']!='1':raise ValueError('original native formula/full-object readback differs')
 boundaries=[r for r in rows if r['kind']=='boundary'];drivers=[r for r in rows if r['kind']=='driver']
 if len(rows)!=9216 or {int(r['seed'])for r in boundaries}!=set(range(4096))or len(drivers)!=5120:raise ValueError('incomplete native fixture controls')
 return dict(checked=len(rows),boundary_checks=4096,driver_checks=5120,mismatches=0,scope='host original-source controls: full private object readback/circular lists and independent driver formula; no KVM claim')
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in plan.items()]
 for r in record(raw/'compiler-results.json.gz')if(raw/'compiler-results.json.gz').exists()else[]:
  rows.append(dict(kind='compiler_result',**r))
  if r.get('reason'):rows.append(dict(kind='first_failure',message=r['reason'],owner='WK batch'if r['status']=='harness_stop'else'SC call bindings'if 'bind-prototype:'in r['reason']else'V types'if any(term in r['reason']for term in ['field-write','write authority','readonly','typed pointer'])else'U effects'))
 if(raw/'native-checks.json.gz').exists():rows.append(dict(kind='native_control',**record(raw/'native-checks.json.gz')))
 if(raw/'source-calls.json.gz').exists():rows.extend(dict(kind='stock_JIT_call',**r)for r in record(raw/'source-calls.json.gz'))
 if(raw/'untimed/context.json.gz').exists():rows.append(dict(kind='compiler_identity',metric='source_key',value=record(raw/'untimed/context.json.gz')['compiler_identity']['source_key']))
 if(raw/'paired/report.csv.gz').exists():rows.extend(csv.DictReader(io.StringIO(gzip.decompress((raw/'paired/report.csv.gz').read_bytes()).decode())))
 for copy in [1,2]:
  clock=raw/f'paired/copy-{copy}/clock.csv.gz'
  if clock.exists():
   observations=list(csv.DictReader(gzip.open(clock,'rt')))
   if len(observations)!=1 or observations[0]['start']!=observations[0]['end']:raise ValueError('clock changed')
   rows.append(dict(kind='guest_clock',copy=copy,clock=observations[0]['start']))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 admitted=sum(r['kind']=='admission'and r.get('status')=='admitted'for r in rows);rows.append(dict(kind='count',metric='fixture_admitted_loads',value=admitted))
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in state.items());counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 prices=[r for r in rows if r['kind']=='call_price'and r['arm']!='native'];native={r['copy']:float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']=='native'};calls=[r for r in rows if r['kind']=='stock_JIT_call']
 if state['paired_complete']:
  if admitted!=6 or len(prices)!=6 or len(calls)!=6 or any(int(r['source_calls'])!=1 or not r['copied_bytes_equal']for r in calls):raise ValueError('incomplete original-body price/readback')
  values=[float(r['ns_per_call'])for r in prices];ratios=[float(r['ns_per_call'])/native[r['copy']]for r in prices];outcome=f'{min(values):.3f}–{max(values):.3f}ns/call, {min(ratios):.3f}–{max(ratios):.3f}x native'
 else:outcome='no added price: '+' | '.join(r.get('message','')for r in rows if r['kind']in ['first_failure','failure'])[:700]
 text=f'Unchanged is_mergeable_anon_vma on private VMA/list inputs: {outcome}. The 136-byte merge object/four 192-byte VMAs exercise null/non-null middle/copy pointers, anonymous identity equality and singleton/two-node circular lists over 4,096 seed values. Two 88-byte anonymous identity objects are never dereferenced; no live MM/lifecycle claim. Host original-body/formula/full-object controls: {state["native_checked"]:,}/9,216. Actual KVM attempts {state["KVM_boots"]}; {admitted} admissions, {counts.get("timed_requests",0)} timed requests/{counts.get("boundary_checks",0)} boundaries, {len(calls)} captured implementation calls. Paired 16,384-minus-4,096-call windows include graph preparation, loop and test API variance. Controlled coverage {24+int(state["paired_complete"])}/279; historical traced 229/279 remains separate. No source/pass/verifier change or agent credit. Shared host, generic extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 stream=io.StringIO(newline='');fields=list(dict.fromkeys(k for r in rows for k in r));writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
