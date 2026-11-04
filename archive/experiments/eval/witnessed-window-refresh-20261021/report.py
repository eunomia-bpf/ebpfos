#!/usr/bin/env python3
"""Reproduce request medians and paired marginal slopes from actual guest blocks."""
import argparse,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));rows=[];actual={};cases_by={};parity=[]
 with gzip.open(raw/'source.csv.gz','rt')as stream:source=list(csv.DictReader(stream))
 counts={r['metric']:r['value']for r in source if r['kind']=='count'}
 for function,fixture in plan['fixtures'].items():
  for copy in ['1','2']:
   with gzip.open(raw/'cases'/function/(copy+'.csv.gz'),'rt')as stream:cases=list(csv.DictReader(stream))
   cases_by[function,copy]=cases
   for arm in ['native','older','older-copy','latest']:
    for calls in fixture['counts']:
     values=[int(r['job_ns'])/int(r['replays'])for r in cases if r['arm']==arm and int(r['count'])==calls];assert len(values)==48;actual[function,copy,arm,calls]=statistics.median(values)
 recorded={}
 for r in source:
  kind=r['kind']
  if kind=='inclusive_window':
   key=(r['function'],r['copy'],r['arm'],int(r['count']));assert key not in recorded and actual[key]==float(r['job_ns']);recorded[key]=float(r['job_ns']);rows.append(dict(kind='request_window',function=r['function'],copy=r['copy'],arm=r['arm'],calls=r['count'],request_ns=r['job_ns']))
  elif kind=='call_price':
   cases=cases_by[r['function'],r['copy']];indexed={(int(c['block']),int(c['count'])):int(c['job_ns'])/int(c['replays'])for c in cases if c['arm']==r['arm']};slopes=[(indexed[block,16384]-indexed[block,4096])/12288 for block in range(48)];assert statistics.median(slopes)==float(r['ns_per_call']);rows.append(dict(kind='marginal_call_price',function=r['function'],copy=r['copy'],arm=r['arm'],ns_per_call=r['ns_per_call'],q25=r['q25'],q75=r['q75'],scope=r['scope']))
  elif kind=='function_outcome':rows.append(dict(kind='compiler',function=r['function'],compiler=r['compiler'],prior_compiler=r['prior_compiler']))
  elif kind=='guest_image'and r['snapshot']=='current':rows.append(dict(kind='guest_image',function=r['function'],copy=r['copy'],image_sha256=r['image_sha256']))
 assert len(recorded)==len(actual)
 gaps=[];large=[]
 for function in sorted(plan['fixtures']):
  for copy in ['1','2']:
   for arm in ['older','older-copy','latest']:
    for calls in [0,1024,4096,16384]:
     native=actual[function,copy,'native',calls];bpf=actual[function,copy,arm,calls];ratio=bpf/native;rows.append(dict(kind='native_comparison',function=function,copy=copy,arm=arm,calls=calls,native_request_ns=native,bpf_request_ns=bpf,extra_request_ns=bpf-native,ratio_native=ratio,scope='ratio of measured window medians; preparation,HPET,loop,output checks and test API included'))
     if calls==0:gaps.append(bpf-native)
     if calls==16384:large.append(ratio)
  common=[calls for calls in [1024,4096,16384]if all(actual[function,copy,arm,calls]<=actual[function,copy,'native',calls]for copy in ['1','2']for arm in ['older','older-copy','latest'])]
  if common:parity.append((function,min(common)))
  rows.append(dict(kind='all_copies_parity',function=function,first_measured_calls=min(common)if common else'',scope='same observed count in all three separately loaded BPF copies in both guests; no interpolation or monotonicity claim'))
 for metric,value in [('functions',len(plan['fixtures'])),('coverage_denominator',279),('source_KVM_guests',counts['KVM_attempts']),('source_matching_requests',counts['matching_timed_requests']),('source_boundary_checks',counts['boundary_checks']),('window_medians_reproduced',len(actual)),('marginal_slopes_reproduced',sum(r['kind']=='marginal_call_price'for r in rows)),('new_KVM_guests',0),('new_priced_names',0),('all_copies_observed_parity_functions',len(parity))]:rows.append(dict(kind='count',metric=metric,value=value))
 native0=[v for(f,c,a,n),v in actual.items()if a=='native'and n==0];bpf0=[v for(f,c,a,n),v in actual.items()if a!='native'and n==0];parity_text=', '.join(f'{f} at {n:,}'for f,n in parity)or'none'
 text=f'Current request windows cover the same {len(plan["fixtures"])}/279 priced functions, including the baud-rate encoder: zero-call native windows cost {min(native0)/1000:.2f}–{max(native0)/1000:.2f}µs and BPF windows {min(bpf0)/1000:.2f}–{max(bpf0)/1000:.2f}µs; differences between arm medians span {min(gaps)/1000:.2f}–{max(gaps)/1000:.2f}µs. At 16,384 calls total-window BPF/native ratios span {min(large):.3f}–{max(large):.3f}x. All-copy parity at observed counts: {parity_text}. All {len(actual)} window medians and {sum(r["kind"]=="marginal_call_price"for r in rows)} marginal slopes reproduce retained guest blocks. Preparation, HPET, loop, output checks and the test API remain included; these windows do not isolate dispatch latency or establish application benefit. Post-hoc accounting reuses {counts["KVM_attempts"]} KVM guests with {int(counts["matching_timed_requests"]):,} matching requests and {int(counts["boundary_checks"]):,} boundary checks; zero new guests or coverage credit. Shared host; generic verifier extensions/cap 2,048 versus upstream 256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`, source `{Path(plan["source_run"]).relative_to(ROOT)}/`.\n'

 fields=list(dict.fromkeys(key for r in rows for key in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
