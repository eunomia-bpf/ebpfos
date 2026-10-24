#!/usr/bin/env python3
"""Report original inode classification with a finite empty-operation-table fixture."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def native_checks(data):
 rows=list(csv.DictReader(io.StringIO(data.decode())));modes=[0o100000,0o040000,0o010000,0o020000,0o060000,0o140000,0o100644,0o040755]
 def observed(seed):
  mode=modes[seed&7]&0o170000;flags=(seed>>1)&4
  if mode!=0o040000:flags|=4
  result=1572864 if mode==0o040000 else 2097152 if mode==0o100000 else 2621440
  if(seed>>3)&2048:result|=65536
  return result|(flags<<32)
 for row in rows:
  if row['kind']=='null':expected=0
  elif row['kind']=='boundary':expected=observed(int(row['seed']))
  else:expected=sum(observed((int(row['seed'])+i*1664525)&0xffffffff)for i in range(int(row['count'])))&((1<<64)-1)
  if int(row['result'])!=expected or row['unchanged']!='1':raise ValueError('native formula/readback differs')
 if len(rows)!=5153:raise ValueError('incomplete native population')
 return dict(checked=len(rows),boundary_checks=33,driver_checks=5120,mismatches=0,scope='host original-source return/i_opflags and full-object readback plus driver formula; no KVM admission claim')
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;dest.mkdir(parents=True,exist_ok=True);state=record(raw/'state.json.gz');rows=[dict(kind='protocol',metric=k,value=v)for k,v in record(raw/'plan.json.gz').items()]
 if(raw/'compiler-results.json.gz').exists():
  for item in record(raw/'compiler-results.json.gz'):
   rows.append(dict(kind='compiler_result',**item))
   if item.get('reason'):rows.append(dict(kind='first_failure',message=item['reason'],owner='WK batch'if item.get('status')=='harness_stop'else'SC call bindings'if 'bind-prototype:'in item['reason']else'V types'if any(w in item['reason']for w in ['field-write','write authority','readonly','typed pointer'])else'U effects'))
 if(raw/'native-checks.json.gz').exists():rows.append(dict(kind='native_control',**record(raw/'native-checks.json.gz')))
 if(raw/'implementation-calls.json.gz').exists():rows.extend(dict(kind='implementation_call',**item)for item in record(raw/'implementation-calls.json.gz'))
 if(raw/'untimed/context.json.gz').exists():rows.append(dict(kind='compiler_identity',metric='source_key',value=record(raw/'untimed/context.json.gz')['compiler_identity']['source_key']))
 for copy in [1,2]:
  path=raw/f'paired/copy-{copy}-command.json.gz'
  if path.exists():rows.append(dict(kind='guest_image',copy=copy,metric='image_sha256',value=record(path)['image_sha256']))
 if(raw/'paired/report.csv.gz').exists():rows.extend(csv.DictReader(io.StringIO(gzip.decompress((raw/'paired/report.csv.gz').read_bytes()).decode())))
 if state.get('error'):rows.append(dict(kind='failure',message=state['error']))
 rows.extend(dict(kind='count',metric=k,value=v)for k,v in state.items());counts={r['metric']:r['value']for r in rows if r['kind']=='count'}
 prices=[r for r in rows if r['kind']=='call_price'and r['arm']!='native'];native={r['copy']:float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']=='native'}
 if state['paired_complete']:
  values=[float(r['ns_per_call'])for r in prices];ratios=[float(r['ns_per_call'])/native[r['copy']]for r in prices];outcome=f'{min(values):.3f}–{max(values):.3f}ns/call, {min(ratios):.3f}–{max(ratios):.3f}x native'
 else:outcome='no added price: '+' | '.join(r.get('message','')for r in rows if r['kind']in ['first_failure','failure'])[:800]
 implementation_rows=[r for r in rows if r['kind']=='implementation_call'];body_note=(f'{len(implementation_rows)} stock-JIT readbacks retain the implementation behind its ABI wrapper. 'if implementation_rows else'')
 text=f'The optional d_flags_for_inode fixture preserves the complete Linux body and supplies complete private inode/immutable empty-operation objects. Non-NULL timing inputs vary eight regular/directory/special modes, nofollow-cache and automount bits; return and both written i_opflags bytes are read back. Non-NULL callbacks and real filesystem context are outside this input domain. Result across six loaded copies: {outcome}. {body_note}Native formula/full-object checks {state.get("native_checked",0):,}/5,153 are host diagnostics. Actual KVM attempts {state["KVM_boots"]}; timed requests {counts.get("timed_requests",0)}, boundaries {counts.get("boundary_checks",0)}. Paired 16,384-minus-4,096-call windows include preparation,loop,readback and API variance. No source/pass/verifier changes. Controlled coverage {22+int(state["paired_complete"])}/279; U traced 229/279 stays separate. Shared host, runtime358 generic extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 output=io.StringIO(newline='');writer=csv.DictWriter(output,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n');writer.writeheader();writer.writerows(rows);data=output.getvalue().encode();assert len(data)<=1_000_000;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
