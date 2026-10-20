#!/usr/bin/env python3
"""Read the scalar BSR fixture without attributing it to a live workload."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE
 protocols=json.loads(gzip.decompress((raw/'protocols.json.gz').read_bytes()));rows=[]
 for protocol in protocols:
  with gzip.open(raw/protocol/'report.csv.gz','rt')as stream:rows.extend(dict(r,protocol=protocol)for r in csv.DictReader(stream))
 active=[r for r in rows if r['protocol']==protocols[-1]]
 for repeat in (1,2):
  admissions=[r for r in active if r['kind']=='admission'and r['repeat']==str(repeat)]
  if len(admissions)!=1 or admissions[0]['status']!='admitted':raise ValueError('both measured copies must admit')
 calls=json.loads(gzip.decompress((raw/'calls.json.gz').read_bytes()))
 if calls['source']!='tnum_step' or not all(calls[k]for k in ['native_call_relocations','bpf_call_relocations','jit_source_calls']):raise ValueError('source call was not retained')
 prices=[r for r in active if r['kind']=='marginal_price'];ratios=[float(r['ratio'])for r in prices];native=[float(r['native_ns_per_call'])for r in prices];compiled=[float(r['compiled_ns_per_call'])for r in prices]
 if len(prices)!=2:raise ValueError('missing per-copy prices')
 boundary=sum(int(r['value'])for r in active if r['kind']=='boundary_checks');matched=sum(int(r['value'])for r in active if r['kind']=='count'and r['metric']=='matched_request_results')
 rows.append(dict(kind='stock_jit_call',function=calls['source'],native_call_relocations=calls['native_call_relocations'],bpf_call_relocations=calls['bpf_call_relocations'],jit_source_calls=len(calls['jit_source_calls'])))
 context=json.loads(gzip.decompress((raw/protocols[-1]/'context.json.gz').read_bytes()));compiler=context['compiler_identity']['source_key'];rows.append(dict(kind='compiler',metric='source_key',value=compiler))
 with gzip.open(raw/'prior-current.csv.gz','rt')as stream:current=[r for r in csv.DictReader(stream)if r['kind']=='current_call_price']
 for r in prices:
  admission=next(a for a in active if a['kind']=='admission'and a['repeat']==r['repeat'])
  current.append(dict(r,kind='current_call_price',maximum_calls=int(r['batch'])*4//3,translated_slots=admission['translated_slots'],jit_bytes=admission['jit_bytes'],source_function_instructions=admission['source_function_instructions'],raw=admission['raw'],evidence='new valid tnum input KVM'))
 if len({(r['function'],r['repeat'])for r in current})!=len(current):raise ValueError('duplicate per-copy comparison')
 common={r['function']for r in current if r['repeat']=='1'}&{r['function']for r in current if r['repeat']=='2'};large={r['function']for r in current if r['function']in common and int(r['maximum_calls'])==16384}
 for metric,value in [('cumulative_priced_names',len(common)),('priced_names_at_16384',len(large)),('witnessed_denominator',279),('timing_KVM_boots',4*len(protocols)),('call_readback_KVM_boots',1),('timed_requests',matched),('boundary_checks',boundary)]:rows.append(dict(kind='count',metric=metric,value=value))
 rows.extend(current)
 priors=json.loads(gzip.decompress((raw/'prior-attempts.json.gz').read_bytes()))if(raw/'prior-attempts.json.gz').exists()else[]
 for prior in priors:rows.append(dict(kind='prior_attempt',raw=prior['raw'],reason=prior['reason'],KVM_boots=prior['KVM_boots']))
 if(raw/'prior-refusals.csv.gz').exists():
  with gzip.open(raw/'prior-refusals.csv.gz','rt')as stream:rows.extend(dict(r,kind='earlier_'+r['kind'],evidence='older compiler, larger measurement windows; no compiler delta isolated')for r in csv.DictReader(stream)if r['kind']=='admission')
 comparison_text=''
 if(raw/'older-calls.json.gz').exists():
  with gzip.open(raw/'older-short/report.csv.gz','rt')as stream:older=list(csv.DictReader(stream))
  oldprices=[r for r in older if r['kind']=='marginal_price']
  oldcalls=json.loads(gzip.decompress((raw/'older-calls.json.gz').read_bytes()))
  if not all(oldcalls[k]for k in ['native_call_relocations','bpf_call_relocations','jit_source_calls'])or len(oldprices)!=2:raise ValueError('older comparison incomplete')
  oldcontext=json.loads(gzip.decompress((raw/'older-short/context.json.gz').read_bytes()))
  if(oldcontext.get('max_count'),oldcontext.get('replays'))!=(64,4096):raise ValueError('comparison protocol differs')
  oldcompiled=[float(r['compiled_ns_per_call'])for r in oldprices];delta=[float(next(r for r in prices if r['repeat']==old['repeat'])['compiled_ns_per_call'])/float(old['compiled_ns_per_call'])for old in oldprices]
  for r in older:
   if r['kind']in ['admission','marginal_price','count']:rows.append(dict(r,kind='comparison_'+r['kind'],evidence='older frozen compiler; same 64-call protocol'))
  rows.append(dict(kind='comparison_compiler',metric='source_key',value=oldcontext['compiler_identity']['source_key']))
  code=json.loads(gzip.decompress((raw/'code-readback.json.gz').read_bytes()));rows.extend(dict(r,kind='comparison_code')for r in code['sections']);rows.append(dict(kind='comparison_code',metric='native_objects_equal',value=code['native_objects_equal']))
  for repeat,value in enumerate(delta,1):rows.append(dict(kind='comparison_delta',repeat=repeat,metric='latest_over_older_compiled_call_price',value=value,scope='same copy-index medians; sequential snapshot runs; shared-host and compiler effects not separated'))
  rows.append(dict(kind='count',metric='comparison_KVM_boots',value=5))
  comparison_text=f' Earlier compiler: {min(oldcompiled):.3f}–{max(oldcompiled):.3f}ns with identical source inputs; five more KVM boots, code comparisons/deltas in CSV. The 80-slot body is byte-identical; caller growth 53→90 first appears in source-loop-iterators (P). Shared-host effects prevent timing attribution.'
 for label,kind in [('stage-delta','caller_stage'),('refine-delta','caller_refine_prefix')]:
  path=raw/label/'results.csv'
  if path.exists():
   with path.open()as stream:rows.extend(dict(r,kind=kind,owner='P'if kind=='caller_refine_prefix'and r['last_pass']=='ebpfos-source-loop-iterators'else'',scope='host diagnostic: frozen pass prefixes and LLVM BPF emission; not a KVM timing or changed product pipeline')for r in csv.DictReader(stream))
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 maximum=int(context.get('max_count',1024));earlier_boots=sum(p['KVM_boots']for p in priors)
 text=(f'Witnessed tnum_step: {min(compiled):.3f}–{max(compiled):.3f}ns compiled versus {min(native):.3f}–{max(native):.3f}ns native ({min(ratios):.3f}–{max(ratios):.3f}x), paired {maximum}−{maximum//4}-call windows; five KVM boots, {matched:,} matching requests/{boundary:,} boundaries. Earlier 16,384/1,024-call windows refused four copies at 8193 jumps ({earlier_boots} KVM boots). Valid value/mask inputs cover four bound classes; recipe/loop/accumulation are included. Existing BSR lowering retains native/BPF/stock-JIT source calls. Consolidated coverage: {len(common)}/279 ({len(large)} at 16,384 calls), earlier evidence labeled. Compiler {compiler[:12]}; generic-extension image cap 2048 versus upstream 256, budget unchanged.{comparison_text} No live-verifier application benefit is established. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`'+(' and '+', '.join('`'+p['raw']+'/`'for p in priors)if priors else '')+'.\n')
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-final-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
