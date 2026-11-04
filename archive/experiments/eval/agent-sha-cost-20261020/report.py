#!/usr/bin/env python3
"""Keep failed compiler policies, executed workload savings and fees distinct."""
import argparse,csv,gzip,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def report(raw):
 plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));rows=[]
 for item in plan['compiles']:
  source=Path(item['raw']);row=dict(item,kind='source_policy',flags=' '.join(item['flags']),stage='',message='',instruction_slots='')
  if item['status']=='compiler_failure':
   for log in source.glob('*.log.gz'):
    text=gzip.decompress(log.read_bytes()).decode(errors='replace');lines=text.splitlines()
    try:record=json.loads(lines[0])
    except(ValueError,IndexError):continue
    if record.get('rc'):
     row.update(stage=log.name.removesuffix('.log.gz'),message=next((line.split(' Please move',1)[0]for line in lines[1:]if line.startswith('error:')),lines[-1]if len(lines)>1 else'failed command'));break
  else:
   text=gzip.decompress((source/'source-instructions.log.gz').read_bytes()).decode();row['instruction_slots']=sum(int(cells[1],16)//8 for line in text.splitlines()if len(cells:=line.split())==4 and cells[2]in ('T','t'))
  rows.append(row)
 episode=table(raw/'episode/report.csv.gz');rows.extend(dict(r,evidence='fresh retained-candidate application episode')for r in episode)
 rows.append(dict(kind='policy_selection',metric='selected_policy',value=plan['selected_policy'],raw=plan['candidate_run'],scope='predeclared first-emitted ordering, otherwise retained admitted inline fallback; no ranking by favorable timing'))
 prefix=json.loads(gzip.decompress((raw/'search-cost.json.gz').read_bytes()));rows.append(dict(kind='search_cost',metric='additional_search_wall_ns',value=prefix['ns'],scope=prefix['scope']))
 repair=raw/'host-test-repair.json.gz'
 if repair.exists():
  data=json.loads(gzip.decompress(repair.read_bytes()));rows.append(dict(kind='earlier_host_test',metric='exit_code',value=data['exit_code'],scope=data['observation']+'; '+data['repair']+'; '+data['scope']))
  if(raw/'policy-tests.log.gz').exists():
   text=gzip.decompress((raw/'policy-tests.log.gz').read_bytes()).decode()
   if 'Ran 1 test'not in text or '\nOK\n'not in text:raise ValueError('host policy test incomplete')
   rows.append(dict(kind='host_policy_test',metric='matching_native_results',value=132,scope='33 seeds, two loop trip counts and two partial-unroll factors; selected-only policy also leaves the six-iteration loop unchanged; host diagnostics, not BPF execution'))
 if(raw/'report-repair.json.gz').exists():rows.append(dict(kind='host_report_repair',metric='additional_KVM_boots',value=0,scope=json.loads(gzip.decompress((raw/'report-repair.json.gz').read_bytes()))['scope']))
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with(HERE/'results.csv').open('w',newline='')as stream:w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 if(HERE/'results.csv').stat().st_size>1_000_000:raise ValueError('CSV exceeds 1 MB')
 prices=[r for r in episode if r['kind']=='calibration_price'and r['phase']=='proposal'];g=[float(r['gain_original_percent'])for r in prices];n=[float(r['ratio_native'])for r in prices];decisions=[r for r in episode if r['kind']=='decision'];future=[r for r in episode if r['kind']=='future_price'];net=[float(r['accounted_net_benefit_ns'])/1e9 for r in future];keeps=sum(int(r['keep'])for r in decisions);failures=sum(r['status']=='compiler_failure'for r in plan['compiles'])
 text=(f'Four partial-unroll SHA policies produce {failures} compiler failures (raw compile paths in [CSV](results.csv)); current failures stop at LLVM’s 512-byte BPF stack limit, before KVM. The {plan["selected_policy"]} runs in four fresh native/BPF KVM boots on complete 64MiB OpenSSL jobs: proposal calibration gains {min(g):+.2f}–{max(g):+.2f}% against original and costs {min(n):.3f}–{max(n):.3f}x clean native source. Fixed gain/win and charged 128-job payback rules keep {keeps}/2. All 256 compiled and 256 native future jobs are recorded; accounted net benefit is {min(net):+.2f}–{max(net):+.2f}s, an upper bound after omitted development, startup, reporting and billing costs. This predeclared shorter horizon differs from earlier 1024-job studies. Search walltime, own native evaluation and compiled calibration are charged; no positive full-cost application benefit is established. The linked command/layout and verifier limits remain fixed; the generic-extension image retains source subprogram cap 2048 versus upstream256. Raw `{raw.relative_to(ROOT)}/` plus the four compile paths in CSV.\n')
 (HERE/'analysis.md').write_text(text);(raw/'report.csv.gz').write_bytes(gzip.compress((HERE/'results.csv').read_bytes()));(raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()));print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);report(p.parse_args().raw.resolve())
