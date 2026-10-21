#!/usr/bin/env python3
"""Keep total request windows separate from marginal compiled-call slopes."""
import argparse,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));rows=[];windows={};counts={};functions=set()
 actual={}
 for function,fixture in plan['fixtures'].items():
  for copy in ['1','2']:
   with gzip.open(raw/'cases'/function/(copy+'.csv.gz'),'rt')as stream:cases=list(csv.DictReader(stream))
   for arm in ['native','older','older-copy','latest']:
    for calls in fixture['counts']:
     values=[int(r['job_ns'])/int(r['replays'])for r in cases if r['arm']==arm and int(r['count'])==calls];assert len(values)==48;actual[(function,copy,arm,calls)]=statistics.median(values)
 for label,source in plan['sources'].items():
  data=list(csv.DictReader(io.StringIO(gzip.decompress((raw/('source-'+label+'.csv.gz')).read_bytes()).decode())))
  for r in data:
   if r['kind']=='count':counts[r['metric']]=counts.get(r['metric'],0)+int(r['value'])if r['value'].isdigit()else counts.get(r['metric'],0)
   if r['kind']=='inclusive_window':
    key=(r['function'],r['copy'],r['arm'],int(r['count']));assert key not in windows;windows[key]=actual[key];assert windows[key]==float(r['job_ns']);functions.add(r['function']);rows.append(dict(kind='request_window',function=r['function'],copy=r['copy'],arm=r['arm'],calls=r['count'],request_ns=r['job_ns'],source_run=source))
   elif r['kind']=='call_price':rows.append(dict(kind='marginal_reference',function=r['function'],copy=r['copy'],arm=r['arm'],ns_per_call=r['ns_per_call'],source_run=source))
   elif r['kind']=='compiler_context'and r['metric']=='source_key':rows.append(dict(kind='compiler',function=r['function'],metric='source_key',value=r['value'],source_run=source))
   elif r['kind']=='clock_context'and r.get('selected'):rows.append(dict(kind='clock',function=r['function'],copy=r['copy'],value=r['selected'],source_run=source))
 ratios={};gaps=[];all_parity=[]
 for function in sorted(functions):
  for copy in ['1','2']:
   for arm in ['older','older-copy','latest']:
    for calls in [0,1024,4096,16384]:
     native=windows[(function,copy,'native',calls)];bpf=windows[(function,copy,arm,calls)];ratio=bpf/native;ratios.setdefault((function,calls),[]).append(ratio);rows.append(dict(kind='native_comparison',function=function,copy=copy,arm=arm,calls=calls,native_request_ns=native,bpf_request_ns=bpf,extra_request_ns=bpf-native,ratio_native=ratio,ns_per_source_call=bpf/calls if calls else'',scope='ratio of recorded window medians; HPET reads, fixture preparation, loop, output checks and BPF test API included'))
     if calls==0:gaps.append(bpf-native)
    parity=[calls for calls in [1024,4096,16384]if windows[(function,copy,arm,calls)]<=windows[(function,copy,'native',calls)]];rows.append(dict(kind='observed_parity',function=function,copy=copy,arm=arm,first_measured_calls=min(parity)if parity else'',scope='measured points only; no inferred crossover or monotonicity'))
  common=[calls for calls in [1024,4096,16384]if all(v<=1 for v in ratios[(function,calls)])]
  if common:all_parity.append((function,min(common)))
  rows.append(dict(kind='all_copies_parity',function=function,first_measured_calls=min(common)if common else'',scope='all three BPF instances in both guests at the same observed call count'))
 for metric,value in [('functions',len(functions)),('coverage_denominator',279),('source_KVM_guests',counts['completed_KVM_boots']),('source_matching_requests',counts['timed_requests']),('source_boundary_checks',counts['boundary_checks']),('source_JIT_calls',counts['stock_JIT_source_calls']),('guest_window_medians_reproduced',len(actual)),('new_KVM_guests',0),('new_priced_names',0),('functions_with_observed_all_copies_parity',len(all_parity))]:rows.append(dict(kind='count',metric=metric,value=value))
 native0=[v for (f,c,a,n),v in windows.items()if a=='native'and n==0];bpf0=[v for (f,c,a,n),v in windows.items()if a!='native'and n==0];large=[v for(f,n),vs in ratios.items()if n==16384 for v in vs];parity=', '.join(f'{f} at {n:,}'for f,n in all_parity)or'none'
 text=f'Total request windows for the same {len(functions)}/279 witnessed names: zero-call native requests cost {min(native0)/1000:.2f}–{max(native0)/1000:.2f}µs, BPF requests {min(bpf0)/1000:.2f}–{max(bpf0)/1000:.2f}µs; differences between arm medians are {min(gaps)/1000:.2f}–{max(gaps)/1000:.2f}µs. At 16,384 calls, BPF/native total-window ratios span {min(large):.3f}–{max(large):.3f}x. Observed parity across all three loaded BPF copies in both guests: {parity} calls. These are controller windows including HPET reads, preparation, loops, output checks and the test API, not isolated dispatch latency; marginal call slopes remain separate CSV rows. All 608 window medians reproduce the retained per-block guest timings. Post-hoc accounting reuses {counts["completed_KVM_boots"]} KVM guests/{counts["timed_requests"]:,} matching requests and makes no new execution, crossover extrapolation or application-benefit claim. Shared host; canonical generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,payload in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(payload))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
