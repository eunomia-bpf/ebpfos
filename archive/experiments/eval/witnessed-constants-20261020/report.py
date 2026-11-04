#!/usr/bin/env python3
"""Keep constant-return witness prices distinct from useful subsystem work."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def report(raw,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE;rows=[];admitted=[]
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()))
 for cohort,names in plan['cohorts'].items():
  data=table(raw/cohort/'report.csv.gz');rows.extend(dict(r,cohort=cohort)for r in data)
  sets=[{r['function']for r in data if r['kind']=='admission'and r['repeat']==str(repeat)and r['status']=='admitted'}for repeat in (1,2)];admitted.extend(sorted(sets[0]&sets[1]))
 calls=json.loads(gzip.decompress((raw/'calls.json.gz').read_bytes()))
 for r in calls:
  if r['source']not in admitted or not r['native_call_relocations']or not r['bpf_call_relocations']or not r['jit_source_calls']:raise ValueError('constant source call not retained')
  rows.append(dict(kind='stock_jit_call',function=r['source'],native_call_relocations=r['native_call_relocations'],bpf_call_relocations=r['bpf_call_relocations'],jit_source_calls=len(r['jit_source_calls'])))
 if len(calls)!=len(admitted):raise ValueError('some admitted constant calls lack stock JIT readback')
 rows.append(dict(kind='compiler',metric='snapshot',value=plan['compiler'],scope='same frozen compiler as the preceding 12 priced functions; this is not a current-compiler performance delta'))
 for metric,value in [('new_witnessed_functions',len(admitted)),('previous_witnessed_functions',12),('total_witnessed_functions',12+len(admitted)),('witnessed_denominator',279),('timing_KVM_boots',8),('call_readback_KVM_boots',len(calls))]:rows.append(dict(kind='count',metric=metric,value=value))
 marginal=[r for r in rows if r['kind']=='marginal_price'];ratios=[float(r['ratio'])for r in marginal];native=[float(r['native_ns_per_call'])for r in marginal];compiled=[float(r['compiled_ns_per_call'])for r in marginal]
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 pricing=(f'Paired 16,384−4,096-call windows cost {min(compiled):.3f}–{max(compiled):.3f}ns compiled versus {min(native):.3f}–{max(native):.3f}ns native ({min(ratios):.3f}–{max(ratios):.3f}x; copy medians, not a confidence interval).'if ratios else'No admitted call has a timing price.')
 text=(f'With frozen compiler {Path(plan["compiler"]).name}, {len(admitted)}/4 additional witnessed constant-return bodies admit in both KVM copies at 16,384 calls. The cohort is __x64_sys_rseq (−ENOSYS), arch_cpu_idle_exit, arch_cpu_idle_prepare and sigaction_compat_abi (void). A fixture-only structural check recognizes effect-free instructions despite absent LLVM effect attributes; source bodies and compiler passes are unchanged. {pricing} Prices include recipe/loop/accumulation; shared-host load is not isolated. Eight timing boots plus {len(calls)} stock-JIT readbacks check every admitted source call; cumulative priced names in the frozen U cohort become {12+len(admitted)}/279, without new subsystem functionality or application benefit. The existing generic-extension image retains cap2048 versus upstream256; verifier limits unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n')
 destination.mkdir(parents=True,exist_ok=True);(destination/'results.csv').write_bytes(data);(destination/'analysis.md').write_text(text)
 for name,body in [('report.csv.gz',data),('analysis.md.gz',text.encode()),('executed-final-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(body))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser(description=__doc__);p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
