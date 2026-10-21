#!/usr/bin/env python3
"""Extract the matched source, relinking and KVM measurements."""
from collections import Counter
from pathlib import Path
import csv,gzip,json,re
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
RAW=ROOT/'results/p-cursor-reloads-20261021'
def read(path):return json.loads(path.read_text())
def barrier(row):
 if row.get('rc')==0:return 'program_load'
 message=row.get('load_verifier_message')or row.get('verifier_message')or''
 if "invalid mem access 'scalar'"in message:return 'scalar_dereference'
 if 'expected=ptr_'in message:return 'typed_pointer_producer'
 if 'mem_or_null'in message:return 'nullable_memory'
 return row.get('load_verifier_class')or row.get('verifier_class')or row.get('verification')or'unmeasured'
def main():
 summary=read(RAW/'measurement-summary.json');metrics=summary['metrics'];plan=read(RAW/'plan.json');rows=[]
 def add(kind,name,before='',after='',detail='',path=RAW):
  rows.append([kind,name,before,after,after-before if type(before)is int and type(after)is int else'',detail,str(path.relative_to(ROOT))])
 states={arm:read(RAW/(arm+'-image-state.json'))for arm in ['before','after']}
 for key in ['closure_complete','named']:add('whole_image',key,metrics['before'][key],metrics['after'][key],'20965 original functions; retained whole-image bank with matched source replacements; configured-image coverage')
 add('whole_image','compiled',sum(bool(x.get('compiled'))for x in states['before']),sum(bool(x.get('compiled'))for x in states['after']))
 for key in ['roots','candidates','program_loads','closed_program_loads']:add('matched_relink',key,metrics['before'][key],metrics['after'][key])
 for key in ['gains','losses']:add('complete_closure_change',key,'',len(summary[key]),'; '.join(summary[key]))
 for name,count in read(RAW/'frontier-classes.json').items():add('starting_failure_class',name,'',count,'Typed entry failures require actual pointer producers/context; numeric bits cannot establish authority')
 for key in ['source_recompilations','changed_units','closed','before_stale','abi_changed_bodies']:
  value=plan[key];add('source',key,'',len(value)if isinstance(value,list)else value,'Same previously prepared source and frozen compiler dependencies in both arms')
 for x in read(RAW/'source-comparison.json'):add('paired_source',x['function'],x['before_stage'],x['stage'],'Final bitcode identical: '+str(x['paired_unit_identical']))
 verdicts={arm:{x['function']:x for x in read(RAW/arm/'verdicts.json')}for arm in ['before','after']};transitions=Counter()
 for name,before in sorted(verdicts['before'].items()):
  after=verdicts['after'][name];transitions[barrier(before),barrier(after)]+=1
  detail='; '.join(arm+': '+(x.get('load_verifier_message')or x.get('verifier_message')or'')[:300]for arm,x in [('before',before),('after',after)])
  add('root_transition',name,barrier(before),barrier(after),detail)
 for (before,after),count in sorted(transitions.items()):add('transition_count',before+' -> '+after,'',count)
 for arm in ['before','after']:
  add('verdict_reuse',arm,'',sum(bool(x.get('identical_reused')or x.get('checkpoint_restored'))for x in verdicts[arm].values()),'Exact ELF and field-authority table; completed KVM receipts retained')
  for kind,count in sorted(Counter(barrier(x)for x in states[arm]if not x.get('admitted')).items()):add('whole_image_frontier',arm+'_'+kind,'',count)
 controls=read(RAW/'verified-controls/summary.json');add('host_controls','cursor_layout_and_graphs','',controls['positive']+controls['excluded'],'4 positive/11 excluded: qualifiers, ownership, pointer overlap, atomics, writes, composed debug expressions and allocation size')
 controls=json.loads((RAW/'address-controls.log').read_text());add('host_controls','address_ABI','',controls['positive_cases']+controls['excluded_cases'],'Idempotence, caller/callee extraction, source ABI, narrowing and ownership exclusions');add('host_controls','returned_views','',controls['returned_view_profiles']+controls['excluded_returned_view_profiles'])
 add('preexisting_test_failure','read_chain_count',78,79,'Both frozen compilers emit 79 rather than expected 78; function bodies are identical between arms; diagnostic only',RAW/'read-controls.log')
 differential=read(RAW/'graph-summary.json');cases=0
 for x in differential:
  add('differential',x['function']+'_'+x['mode']+'_'+x['arm'],'',x['cases'],json.dumps(x,sort_keys=True),RAW/('graph-'+x['mode']))
  if x['mode']=='l1'and x['arm']=='after':
   cases+=x['cases'];name=x['function'];executed=RAW/'graphs'/name/'after-executed-unit.bc.gz';unit=RAW/'after'/name/'unit.bc.gz'
   assert gzip.decompress(executed.read_bytes())==gzip.decompress(unit.read_bytes()),name
   add('differential',name+'_final_unit_equal','',True,'Unmodified canonical kernel IR recompiled natively in separate Linux KVM; returns and all object bytes compared; declared pointer slots normalized')
 for mode in ['native','canonical','l1']:
  text=(RAW/('graph-'+mode)/'serial.log').read_text(errors='replace');add('kernel',mode,'',re.search(r'Linux \(none\).*?GNU/Linux',text).group(0))
 add('compiler','LLVM','','18.1.3','C++ LLVM passes, LLVM MC/BPF backend and libbpf C API; no kernel or verifier changes')
 add('kernel_limitation','canonical','','configured-image coverage, not upstream-stock admission','Retained configured BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; NULL/typed-byte-call gaps; canonical TEST_RUN=-524; strict-L1 used for execution')
 with (OUT/'comparison.csv').open('w',newline='')as stream:
  writer=csv.writer(stream,lineterminator='\n');writer.writerow(['kind','name','before','after','delta','detail','raw']);writer.writerows(rows)
 assert (OUT/'comparison.csv').stat().st_size<1_000_000
 assert not summary['losses'],summary['losses']
 delta=metrics['after']['closure_complete']-metrics['before']['closure_complete']
 (OUT/'analysis.md').write_text(f"The C++ compiler now recovers exact optimized local pointer-slot descriptions and closes numeric cursor observations in scalar fields of mixed records, reusing existing storage checks. Across {plan['source_recompilations']} matched source compilations and {metrics['after']['roots']} relinked roots, complete closures rise **{metrics['before']['closure_complete']:,} → {metrics['after']['closure_complete']:,} (+{delta}; no losses)**; admitted named bodies rise **{metrics['before']['named']:,} → {metrics['after']['named']:,}**. **{cases} strict-L1 KVM cases** for `memparse`, `FSE_initDState` and `ZSTD_initFseState` match separate native IR execution on returns and all 72/648 object bytes, with declared pointer slots normalized. Layout/ABI controls pass; an older read-chain count assertion fails identically in both arms. Typed entry producers and other recorded stops remain. This is configured-image coverage, **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-cursor-reloads-20261021/`.\n")
 print(json.dumps(dict(metrics=metrics,differential_cases=cases,csv_rows=len(rows)),indent=2))
if __name__=='__main__':main()
