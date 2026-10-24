#!/usr/bin/env python3
"""Report an owned scheduler graph and every measured outcome."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
KEYS=[-(1<<62),-(1<<32),-1024,-1,0,1,1024,1<<32,1<<62,-(1<<63),(1<<63)-1,-17,17,-4096,4096,1048576]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def eligible(seed):
 average=((seed>>4)&8191)-4096;load=(seed>>17)&1023
 if seed&1 and seed&2:
  weight=((seed>>9)&511)+1;shift=(seed>>2)&3
  if shift:weight=max(weight>>shift,2)
  average+=(((seed>>19)&1023)-512)*weight;load+=weight
 return int(average>=KEYS[(seed>>4)&15]*load)
def native_checks(data):
 rows=list(csv.DictReader(io.StringIO(data.decode())));failures=[];seen=set()
 for row in rows:
  count=int(row['count']);seed=int(row['seed']);expected=0
  for index in range(count):
   mixed=(seed+index*1664525)&0xffffffff;expected+=eligible(mixed);seen.add(((mixed>>4)&15,mixed&3,(mixed>>2)&3))
  if int(row['result'])!=expected:failures.append(row)
 assert len(rows)==5120 and not failures,failures[:3]
 assert len(seen)==256,len(seen)
 return dict(checked=len(rows),mismatches=0,classes=len(seen),scope='host native driver checked against unbounded integer formula; no KVM/admission claim')
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True)
 state=record(raw/'state.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in record(raw/'plan.json.gz').items()]
 if(raw/'compiler-results.json.gz').exists():
  for item in record(raw/'compiler-results.json.gz'):
   rows.append(dict(kind='compiler_result',**item))
   if item.get('reason'):rows.append(dict(kind='first_failure',message=item['reason'],owner='SC call bindings'if 'bind-prototype:'in item['reason']else'V types'if any(word in item['reason']for word in ['field-write','write authority','readonly','typed pointer'])else'U effects'))
 for name,kind in [('native-checks.json.gz','native_control'),('prior-whole-extract.json.gz','prior_whole_census'),('handoff-repair.json.gz','orchestration_repair')]:
  if(raw/name).exists():rows.append(dict(kind=kind,**record(raw/name)))
 if(raw/'fixture-controls.json.gz').exists():rows.extend(dict(kind='fixture_control',**item)for item in record(raw/'fixture-controls.json.gz'))
 if(raw/'untimed/context.json.gz').exists():rows.append(dict(kind='compiler_identity',metric='source_key',value=record(raw/'untimed/context.json.gz')['compiler_identity']['source_key']))
 for copy in [1,2]:
  path=raw/f'paired/copy-{copy}-command.json.gz'
  if path.exists():rows.append(dict(kind='guest_image',copy=copy,metric='image_sha256',value=record(path)['image_sha256']))
 if(raw/'paired/report.csv.gz').exists():rows.extend(csv.DictReader(io.StringIO(gzip.decompress((raw/'paired/report.csv.gz').read_bytes()).decode())))
 else:
  for path in sorted(raw.glob('paired/copy-*/admission.csv.gz')):
   rows.extend(dict(kind='admission',copy=path.parent.name.removeprefix('copy-'),**item)for item in csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in state.items())
 counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 price=[r for r in rows if r['kind']=='call_price'and r['arm']=='latest'];native={r['copy']:float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']=='native'}
 if state['paired_complete']:
  ns=[float(r['ns_per_call'])for r in price];ratios=[float(r['ns_per_call'])/native[r['copy']]for r in price];outcome=f'{min(ns):.3f}–{max(ns):.3f}ns/call, {min(ratios):.3f}–{max(ratios):.3f}x native'
 else:
  failures=[r.get('message','')for r in rows if r['kind']in ['first_failure','failure']];outcome='no added price: '+' | '.join(failures)[:800]
 text=f'The optional fixture calls unchanged vruntime_eligible on a complete private 256-byte cfs_rq and 256-byte current sched_entity, with null/off-run-queue/on-run-queue states, four shifts and 16 signed keys including wide products. Result: {outcome}. Host native/formula checks {state.get("native_checked",0)}/5,120 cover 256 key/state/shift classes. Actual KVM attempts {state["KVM_boots"]}; timed requests {counts.get("timed_requests",0)}, boundaries {counts.get("boundary_checks",0)}. Paired 16,384-minus-4,096-call windows include graph preparation, loop and API variance; no kernel task context, source/pass/verifier changes. Controlled coverage {21+int(state["paired_complete"])}/279; inherited U229/279 remains a separate method. Shared host, runtime358 generic extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 if(raw/'handoff-repair.json.gz').exists():text=text.rstrip()+' Initial selector handoff failed before KVM and was repaired by restoring the frozen compressed extraction tool; prior raw `'+record(raw/'handoff-repair.json.gz')['prior_raw']+'/`.\n'
 fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;(dest/'results.csv').write_bytes(data);(raw/'report.csv.gz').write_bytes(gzip.compress(data))
 (dest/'analysis.md').write_text(text)
 for name,data in [('analysis.md.gz',text.encode()),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
