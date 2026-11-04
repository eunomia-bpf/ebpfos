#!/usr/bin/env python3
"""Report the normalization fixture, including every first refusal."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
SAMPLES=[-3000000001,-3000000000,-1000000001,-1000000000,-999999999,-1,0,1,999999999,1000000000,1000000001,1999999999,2000000000,2000000001,3000000000,3000000001]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def native_checks(data):
 rows=list(csv.DictReader(io.StringIO(data.decode())));failures=[];mask=(1<<64)-1
 def fields(seed):
  carry,nsec=divmod(SAMPLES[seed&15],1000000000);return (seed&8191)-4096+carry,nsec
 for row in rows:
  seed=int(row['seed']);count=int(row['count'])
  if row['kind']=='boundary':good=(int(row['tv_sec']),int(row['tv_nsec']))==fields(seed)
  else:
   expected=0
   for index in range(count):
    sec,nsec=fields((seed+index*1664525)&0xffffffff);observed=0
    for byte in sec.to_bytes(8,'little',signed=True)+nsec.to_bytes(8,'little',signed=True):observed=((observed*1099511628211)^byte)&mask
    expected=(expected+observed)&mask
   good=int(row['result'])==expected
  if not good:failures.append(row)
 assert len(rows)==250 and not failures,failures
 return dict(checked=len(rows),mismatches=len(failures),scope='host native Linux output and complete driver hash; no KVM/admission claim')
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');plan=record(raw/'plan.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in plan.items()];failures=[]
 if(raw/'compiler-results.json.gz').exists():
  for item in record(raw/'compiler-results.json.gz'):
   rows.append(dict(kind='compiler_result',**item))
   if item.get('reason'):
    message=item['reason'];failures.append(message);owner='SC call bindings'if 'bind-prototype:'in message else'V types'if any(word in message for word in ['field-write','write authority','readonly','typed pointer'])else'P assembly'if 'assembly' in message else'U effects'
    rows.append(dict(kind='first_failure',message=message,owner=owner))
 if(raw/'native-checks.json.gz').exists():rows.append(dict(kind='native_control',**record(raw/'native-checks.json.gz')))
 if(raw/'prior-whole-extract.json.gz').exists():rows.append(dict(kind='prior_whole_census',**record(raw/'prior-whole-extract.json.gz')))
 if(raw/'fixture-controls.json.gz').exists():rows.extend(dict(kind='fixture_control',**item)for item in record(raw/'fixture-controls.json.gz'))
 if(raw/'untimed/context.json.gz').exists():
  context=record(raw/'untimed/context.json.gz');rows.append(dict(kind='compiler_identity',metric='source_key',value=context['compiler_identity']['source_key'],source='untimed/context.json.gz'))
 for copy in [1,2]:
  source=f'paired/copy-{copy}-command.json.gz'
  if(raw/source).exists():rows.append(dict(kind='guest_image',copy=copy,metric='image_sha256',value=record(raw/source)['image_sha256'],source=source))
 paired=[]
 if(raw/'paired/report.csv.gz').exists():paired=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'paired/report.csv.gz').read_bytes()).decode())));rows.extend(paired)
 if state.get('error'):failures.append(state['error']);rows.append(dict(kind='failure',message=state['error']))
 for key,value in state.items():rows.append(dict(kind='count',metric=key,value=value))
 price=[r for r in paired if r.get('kind')=='call_price'and r.get('arm')=='latest'];native={r['copy']:float(r['ns_per_call'])for r in paired if r.get('kind')=='call_price'and r.get('arm')=='native'}
 outcome='no added price: '+' | '.join(failures)[:800]
 if state['paired_complete']:
  ns=[float(r['ns_per_call'])for r in price];ratios=[float(r['ns_per_call'])/native[r['copy']]for r in price]
  outcome=f'{min(ns):.3f}–{max(ns):.3f}ns/call, {min(ratios):.3f}–{max(ratios):.3f}x native'
 counts={r['metric']:r['value']for r in paired if r.get('kind')=='count'}
 text=f'An optional fixture preserves the unmodified set_normalized_timespec64 body, its eight-byte local scratch and empty assembly, supplies a complete 16-byte typed output and 16 bounded signed nanosecond classes, and hashes every output byte. Result: {outcome}. Two KVM copies check {counts.get("timed_requests",0)} timed requests and {counts.get("boundary_checks",0)} boundaries; actual KVM attempts {state["KVM_boots"]}. Native output/driver checks {state.get("native_checked",0)}/250 and fixture controls are host diagnostics. Paired 16,384-minus-4,096-call windows include input preparation, loop, hashing and API variance; source, lowering passes and verifier are unchanged. Controlled coverage is {20+int(state["paired_complete"])}/279; inherited U traced coverage stays 229/279 as a separate method. Shared host; custom runtime358 guest with generic verifier extensions/cap 2,048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
