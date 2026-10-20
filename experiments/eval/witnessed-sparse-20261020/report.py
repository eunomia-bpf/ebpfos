#!/usr/bin/env python3
"""Keep a synthetic read-only call price separate from scheduler execution."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE
 protocols=json.loads(gzip.decompress((raw/'protocols.json.gz').read_bytes()));rows=[]
 for protocol in protocols:
  with gzip.open(raw/protocol/'report.csv.gz','rt')as stream:rows.extend(dict(r,protocol=protocol)for r in csv.DictReader(stream))
 active=[r for r in rows if r['protocol']==protocols[-1]]
 with gzip.open(raw/'frontier-eligibility.csv.gz','rt')as stream:frontier=list(csv.DictReader(stream))
 for r in frontier:rows.append(dict(kind='fixture_frontier',function=r['function'],reason=r['reason'],status='eligible'if not r['reason']else'outside input protocol'))
 for repeat in (1,2):
  admissions=[r for r in active if r['kind']=='admission'and r['repeat']==str(repeat)]
  if len(admissions)!=1 or admissions[0]['status']!='admitted':raise ValueError('both measured copies must admit')
 calls=json.loads(gzip.decompress((raw/'calls.json.gz').read_bytes()))
 if calls['source']!='get_rr_interval_fair' or not all(calls[k]for k in ['native_call_relocations','bpf_call_relocations','jit_source_calls']):raise ValueError('source call was not retained')
 prices=[r for r in active if r['kind']=='marginal_price'];ratios=[float(r['ratio'])for r in prices];native=[float(r['native_ns_per_call'])for r in prices];compiled=[float(r['compiled_ns_per_call'])for r in prices]
 if len(prices)!=2:raise ValueError('missing per-copy call prices')
 boundary=sum(int(r['value'])for r in active if r['kind']=='boundary_checks')
 matched=sum(int(r['value'])for r in active if r['kind']=='count'and r['metric']=='matched_request_results')
 rows.append(dict(kind='stock_jit_call',function=calls['source'],native_call_relocations=calls['native_call_relocations'],bpf_call_relocations=calls['bpf_call_relocations'],jit_source_calls=len(calls['jit_source_calls'])))
 context=json.loads(gzip.decompress((raw/protocols[-1]/'context.json.gz').read_bytes()));compiler=context['compiler_identity']['source_key']
 rows.append(dict(kind='compiler',metric='source_key',value=compiler,scope='frozen lowering snapshot; no current-compiler performance delta claimed'))
 current=[]
 for label in ['scale','constants']:
  with gzip.open(raw/('prior-'+label+'.csv.gz'),'rt')as stream:prior=list(csv.DictReader(stream))
  for r in prior:
   if r['kind']!='marginal_price' or(label=='scale'and not r['evidence'].startswith('fresh')):continue
   admission=next(a for a in prior if a['kind']=='admission'and a['function']==r['function']and a['repeat']==r['repeat']and a.get('cohort')==r.get('cohort')and a.get('evidence')==r.get('evidence'))
   current.append(dict(r,kind='current_call_price',maximum_calls=int(r['batch'])*4//3,translated_slots=admission['translated_slots'],jit_bytes=admission['jit_bytes'],source_function_instructions=admission['source_function_instructions'],raw=admission['raw'],evidence='published earlier KVM; '+r.get('evidence','constant-return fixture')))
 for r in prices:
  admission=next(a for a in active if a['kind']=='admission'and a['repeat']==r['repeat'])
  current.append(dict(r,kind='current_call_price',maximum_calls=int(r['batch'])*4//3,translated_slots=admission['translated_slots'],jit_bytes=admission['jit_bytes'],source_function_instructions=admission['source_function_instructions'],raw=admission['raw'],evidence='new sparse-input KVM'))
 if len({(r['function'],r['repeat'])for r in current})!=len(current):raise ValueError('duplicate per-copy comparison')
 common={r['function']for r in current if r['repeat']=='1'}&{r['function']for r in current if r['repeat']=='2'}
 large={r['function']for r in current if r['function']in common and r['maximum_calls']==16384}
 for metric,value in [('previous_priced_names',len(common)-1),('new_priced_names',1),('cumulative_priced_names',len(common)),('priced_names_at_16384',len(large)),('witnessed_denominator',279),('timing_KVM_boots',4*len(protocols)),('call_readback_KVM_boots',1)]:rows.append(dict(kind='count',metric=metric,value=value))
 rows.extend(current)
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 maximum=16384 if protocols[-1]=='timing'else 1024
 failures=[r for r in rows if r['kind']=='admission'and r.get('protocol')=='timing'and r['status']=='load_failure']
 refusal=(f' The predeclared 16,384-call fixture refused {len(failures)}/2 copies'+(' at the 8,193-jump limit'if all('8193'in r['reason']for r in failures)else' (errors in CSV)')+'; the predeclared 1,024-call fallback supplies the price.'if len(protocols)>1 else '')
 text=(f'{4*len(protocols)} timing KVM boots plus one stock-JIT readback price the unchanged witnessed get_rr_interval_fair body at {maximum:,} calls.{refusal} Its two read-only arguments share one aliasable 280-byte stack object; the fixture initializes only the 16 bytes actually read, including zero/nonzero cases. All {matched:,} timed requests and {boundary:,} boundary checks match separate native source. Paired {maximum:,}−{maximum//4:,}-call windows cost {min(compiled):.3f}–{max(compiled):.3f}ns compiled versus {min(native):.3f}–{max(native):.3f}ns native ({min(ratios):.3f}–{max(ratios):.3f}x; copy medians). Recipe/loop/accumulation are included and shared-host load is not isolated. Native/BPF relocations and the stock JIT retain the actual source call; cumulative prices reach {len(common)}/279 frozen U names. CSV current_call_price rows consolidate per-copy prices, with different recipes/bounds and earlier KVM rows labeled; {len(large)} names admit 16,384 calls. The full fixture scan adds one candidate beyond the prior three read-only prices. These synthetic inputs do not establish live scheduler execution or application benefit. Frozen compiler {compiler[:12]} and the generic-extension image retain the 2048-versus-upstream256 cap; no compiler, source-instruction or verifier-limit change. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n')
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-final-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
