#!/usr/bin/env python3
"""Keep fixture controls, real admissions and inclusive prices distinct."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def native_checks(data):
 rows=list(csv.DictReader(io.StringIO(data.decode())));expected=[4294967295,0,1,9,10,4294967295,4294967295,123,4294967279,4294967295,4294967295,4294967295,4294967295,4294967295,4294967295,4294967295,123456789,987654321,1000000000,4294967295,2147483647,2147483648,4294967295,4294967295,4294967295,4294967295,8,15,4294967270,4294967279,429496728,429496727]
 boundaries=[r for r in rows if r['kind']=='boundary'];drivers=[r for r in rows if r['kind']=='driver']
 if len(boundaries)!=317 or len(drivers)!=5120:raise ValueError('incomplete native qstr controls')
 for r in rows:
  if r['unchanged']!='1':raise ValueError('native qstr or name mutated')
  if r['kind']=='driver':wanted=sum(expected[((int(r['seed'])+i*1664525)&0xffffffff)&31]for i in range(int(r['count'])))
  elif int(r['seed'])<32:wanted=expected[int(r['seed'])]
  else:continue
  if int(r['result'])!=wanted:raise ValueError('original native parser/driver differs')
 return dict(checked=len(rows),boundary_checks=len(boundaries),driver_checks=len(drivers),mismatches=0,scope='host original-source controls; independent decimal oracle/full qstr+name readback and driver sum; no KVM claim')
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
 rows.append(dict(kind='fixture_frontier',function='perf_event_validate_size',source='results/wk-witnessed-perf-size-layout-20261021-01/',KVM_boots=0,scope='original source inspection;16KiB rejection boundary needs a coherent large sibling group; no price, compiler or verifier attempt'))
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in state.items());counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 prices=[r for r in rows if r['kind']=='call_price'and r['arm']!='native'];native={r['copy']:float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']=='native'};calls=[r for r in rows if r['kind']=='stock_JIT_call']
 if state['paired_complete']:
  if admitted!=6 or len(prices)!=6 or len(calls)!=6 or any(int(r['source_calls'])!=1 or not r['copied_bytes_equal']for r in calls):raise ValueError('incomplete original-body price/readback')
  values=[float(r['ns_per_call'])for r in prices];ratios=[float(r['ns_per_call'])/native[r['copy']]for r in prices];outcome=f'{min(values):.3f}–{max(values):.3f}ns/call, {min(ratios):.3f}–{max(ratios):.3f}x native'
 else:outcome='no added price: '+' | '.join(r.get('message','')for r in rows if r['kind']in ['first_failure','failure'])[:700]
 text=f'Original name_to_int on complete private qstr/name objects: {outcome}. Thirty-two timed string classes include valid decimals, leading zeroes, invalid bytes, embedded NUL and the conservative 32-bit limit; every name object is 16 bytes and terminated. Host original-body/oracle/full-object controls: {state["native_checked"]:,}/5,437. Actual KVM attempts {state["KVM_boots"]}; {admitted} admissions, {counts.get("timed_requests",0)} timed requests/{counts.get("boundary_checks",0)} boundaries and {len(calls)} captured original-body calls. Paired 16,384-minus-4,096-call windows include qstr preparation, loop and test API variance. Controlled coverage {25+int(state["paired_complete"])}/279; historical traced 229/279 stays separate. No filesystem lookup or live-kernel workload claim. Existing compiler/verifier, generic extensions/cap 2,048 versus upstream 256; whole compiled-kernel overhead unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`; source inspection `results/wk-witnessed-perf-size-layout-20261021-01/` (0 KVM).\n'
 stream=io.StringIO(newline='');fields=list(dict.fromkeys(k for r in rows for k in r));writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds1MB')
 (dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
