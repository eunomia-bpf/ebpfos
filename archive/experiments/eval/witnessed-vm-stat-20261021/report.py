#!/usr/bin/env python3
"""Report unchanged VM accounting on private complete source-layout objects."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def native_checks(data):
 rows=list(csv.DictReader(io.StringIO(data.decode())));flags=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,259,263];pages=[-256,-1,0,1,2,16,64,256];mask=(1<<64)-1
 def observed(seed):
  values=[1048576+(seed&65535),8192+((seed>>18)&1023),4096+((seed>>8)&1023),2048+((seed>>3)&255)];flag=flags[seed&15];delta=pages[(seed>>4)&7];values[0]+=delta
  if flag&262==4:values[2]+=delta
  elif flag&256:values[3]+=delta
  elif flag&10==2:values[1]+=delta
  result=0
  for value in values:result=((result*1099511628211)^value)&mask
  return result
 for row in rows:
  expected=observed(int(row['seed']))if row['kind']=='boundary'else sum(observed((int(row['seed'])+i*1664525)&0xffffffff)for i in range(int(row['count'])))&mask
  if int(row['result'])!=expected or row['unchanged']!='1':raise ValueError('native VM accounting formula/full-object readback differs')
 if len(rows)!=5248:raise ValueError('incomplete native population')
 return dict(checked=len(rows),boundary_checks=128,driver_checks=5120,mismatches=0,scope='host original-source four-counter/full1216-byte object readback and driver formula; no KVM admission claim')
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in record(raw/'plan.json.gz').items()]
 if(raw/'compiler-results.json.gz').exists():
  for item in record(raw/'compiler-results.json.gz'):
   rows.append(dict(kind='compiler_result',**item))
   if item.get('reason'):rows.append(dict(kind='first_failure',message=item['reason'],owner='WK batch'if item.get('status')=='harness_stop'else'SC call bindings'if 'bind-prototype:'in item['reason']else'V types'if any(w in item['reason']for w in ['field-write','write authority','readonly','typed pointer'])else'U effects'))
 if(raw/'native-checks.json.gz').exists():rows.append(dict(kind='native_control',**record(raw/'native-checks.json.gz')))
 if(raw/'source-calls.json.gz').exists():rows.extend(dict(kind='stock_JIT_call',**item)for item in record(raw/'source-calls.json.gz'))
 if(raw/'untimed/context.json.gz').exists():rows.append(dict(kind='compiler_identity',metric='source_key',value=record(raw/'untimed/context.json.gz')['compiler_identity']['source_key']))
 for copy in [1,2]:
  path=raw/f'paired/copy-{copy}-command.json.gz'
  if path.exists():rows.append(dict(kind='guest_image',copy=copy,metric='image_sha256',value=record(path)['image_sha256']))
 if(raw/'paired/report.csv.gz').exists():rows.extend(csv.DictReader(io.StringIO(gzip.decompress((raw/'paired/report.csv.gz').read_bytes()).decode())))
 if(raw/'storage-relocation.json.gz').exists():rows.extend(dict(kind='storage_relocation',**item)for item in record(raw/'storage-relocation.json.gz')['relocations'])
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in state.items());counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 prices=[r for r in rows if r['kind']=='call_price'and r['arm']!='native'];native={r['copy']:float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']=='native'}
 if state['paired_complete']:
  values=[float(r['ns_per_call'])for r in prices];ratios=[float(r['ns_per_call'])/native[r['copy']]for r in prices];outcome=f'{min(values):.3f}–{max(values):.3f}ns/call, {min(ratios):.3f}–{max(ratios):.3f}x native'
 else:outcome='no added price: '+' | '.join(r.get('message','')for r in rows if r['kind']in ['first_failure','failure'])[:800]
 calls=[r for r in rows if r['kind']=='stock_JIT_call']
 if state['paired_complete']and(len(calls)!=6 or any(not int(r['source_calls'])or not r['copied_bytes_equal']for r in calls)):raise ValueError('source-call readback incomplete')
 body_note=f'{len(calls)} captured JIT transfers reach the original body. 'if calls else''
 moved=record(raw/'storage-relocation.json.gz')['relocations']if(raw/'storage-relocation.json.gz').exists()else[]
 storage_note=f'Idle ELF relocation preserves {len(moved)} paths/bytes/modes ({sum(r["bytes"]for r in moved):,} logical bytes). 'if moved else''
 text=f'The unchanged vm_stat_account body receives a complete private 1,216-byte source-layout object. Sixteen flag classes/eight signed page deltas exercise total/data/executable/stack accounting; four positive counters are initialized and all four written words observed. This quiescent counter fixture does not model live mm state or concurrency. Result: {outcome}. {body_note}Host formula/full-object controls {state.get("native_checked",0):,}/5,248. Actual KVM attempts {state["KVM_boots"]}; timed requests {counts.get("timed_requests",0)}, boundaries {counts.get("boundary_checks",0)}. Paired 16,384-minus-4,096-call windows include preparation, loop, readback and API variance. {storage_note}No source/pass/verifier changes. Controlled coverage {23+int(state["paired_complete"])}/279; U traced 229/279 stays separate. Shared host, runtime358 generic extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 output=io.StringIO(newline='');writer=csv.DictWriter(output,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n');writer.writeheader();writer.writerows(rows);data=output.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
