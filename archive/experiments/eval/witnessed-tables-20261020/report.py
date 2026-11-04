#!/usr/bin/env python3
"""Report original-source table fixtures, including actual compiler stops."""
import argparse,collections,csv,gzip,io,json,statistics,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def records(p):
 with gzip.open(p,'rt')as f:return list(csv.DictReader(f))
def report(raw,report_dir=None):
 dest=Path(report_dir)if report_dir else HERE;protocols=json.loads(gzip.decompress((raw/'protocols.json.gz').read_bytes()));plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));rows=[];boots=0
 for label in protocols:
  code=raw/label;table=code/'report.csv.gz'
  if table.exists():
   # Read after supplementary call audits, in a fresh process. This reader
   # also works after the owned work directory has been retired.
   subprocess.run([sys.executable,str(HERE.parent/'witnessed-pure-20261020/report.py'),str(code),'--report-dir',str(ROOT/'.build/wk-whole-kernel/tables-final-derived'/raw.name/label)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
   rows.extend(dict(r,protocol=label,raw=str(code.relative_to(ROOT)))for r in records(table))
  else:
   for r in records(code/'manifest.csv.gz'):rows.append(dict(r,kind=r['status'],protocol=label,raw=str(code.relative_to(ROOT)),owner='V'if any(s in r.get('reason','')for s in ['prototype or type version','BTF type'])else'SC'if 'link-independent'in r.get('reason','')else'',scope='host compiler outcome; no admission or price'))
 if(raw/'orchestration-failure.log.gz').exists():rows.append(dict(kind='orchestration_failure',reason='audit called with functions instead of function',KVM_boots=0,scope='after four completed timing boots; corrected orchestration resumes retained timings, no compiler or verifier change'))
 calls=json.loads(gzip.decompress((raw/'calls.json.gz').read_bytes()))if(raw/'calls.json.gz').exists()else[]
 rows.extend(dict(r,kind='source_call_readback')for r in calls)
 if(raw/'frontier-eligibility.csv.gz').exists():rows.extend(dict(r,kind='fixture_eligibility',scope='279-name host input-recipe scan; eligibility supplies no admission or price')for r in records(raw/'frontier-eligibility.csv.gz'))
 for receipt in sorted(raw.glob('recipe*/*readback/control.rc.gz')):
  rc=int(gzip.decompress(receipt.read_bytes()));rows.append(dict(kind='recipe_attempt',raw=str(receipt.parent.relative_to(ROOT)),result=rc,status='passed'if rc==0 else'fixture refused legitimate EAGAIN',scope='supplemental native-source KVM cases, outside timed windows'))
  if rc==0:rows.extend(dict(r,kind='native_recipe_coverage',raw=str(receipt.parent.relative_to(ROOT)),scope='native source in KVM; supplemental cases, not additional compiled comparisons')for r in records(receipt.parent/'summary.csv.gz'))
 if(raw/'recipe-v2/build.log.gz').exists():rows.append(dict(kind='recipe_setup',KVM_boots=0,status='guest-tree label collision before KVM',scope='retained host orchestration failure; distinct transport label repairs it'))
 inter=raw/('interleaved-hpet'if(raw/'interleaved-hpet/state.json.gz').exists()else'interleaved')
 if(inter/'state.json.gz').exists()and json.loads(gzip.decompress((inter/'state.json.gz').read_bytes())).get('complete'):
  subprocess.run([sys.executable,str(HERE.parent/'witnessed-tnum-paired-20261020/report.py'),str(inter),'--report-dir',str(ROOT/'.build/wk-whole-kernel/tables-final-interleaved'/raw.name)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
  for copy in [1,2]:
   if any(int(r['inner_sum_ns'])for r in records(inter/f'copy-{copy}/cases.csv.gz')):raise ValueError('untimed fixture has inner timing')
  paired=records(inter/'report.csv.gz');rows.extend(dict(r,kind='interleaved_'+r['kind'],scope=r.get('scope','')+'; identical compiled objects, not compiler versions')for r in paired)
  for copy in ['1','2']:
   blocks={(r['arm'],int(r['block'])):float(r['ns_per_call'])for r in paired if r['kind']=='block_price'and r['copy']==copy};prices={r['arm']:float(r['ns_per_call'])for r in paired if r['kind']=='call_price'and r['copy']==copy}
   for arm in ['older','older-copy','latest']:
    delta=[blocks[(arm,b)]-blocks[('native',b)]for b in range(48)];q=statistics.quantiles(delta,n=4,method='inclusive');rows.append(dict(kind='interleaved_over_native',copy=copy,arm=arm,ns_per_call=statistics.median(delta),q25=q[0],q75=q[2],ratio=prices[arm]/prices['native'],scope='paired per-block differences; preparation,hashing,loop and varying test-API/control work included'))
 original=raw/'interleaved'
 if(original/'state.json.gz').exists()and not json.loads(gzip.decompress((original/'state.json.gz').read_bytes())).get('complete'):
  for receipt in sorted(original.glob('copy-*/clock.csv.gz')):
   rows.extend(dict(r,kind='rejected_clock_copy',raw=str(receipt.parent.relative_to(ROOT)),scope='kernel-selected clock pair rejected; no timing accepted from either guest')for r in records(receipt))
 for part in ['body','caller']:
  path=raw/('contract-'+part+'.json.gz')
  if path.exists():
   contracts=json.loads(gzip.decompress(path.read_bytes()))['functions']['tty_termios_encode_baud_rate']
   rows.extend(dict(kind='callable_contract',part=part,canonical_prototype=r['canonical_prototype'],type_versions=json.dumps(r['type_versions'],sort_keys=True),scope='C++/libbpf BTF model readback of emitted object; host diagnostic')for r in contracts)
 for name in plan.get('prior_runs',[]):
  prior=Path(name);oldboots=len(list(prior.rglob('control.rc.gz')));rows.append(dict(kind='prior_attempt',raw=str(prior.relative_to(ROOT)),KVM_boots=oldboots,scope='earlier measured fixture; excluded from current prices'if oldboots else'host preparation/compile-only attempt; no guest execution'))
  snapshot=raw/('prior-'+prior.name+'.csv.gz')
  if not snapshot.exists()and(prior/'report.csv.gz').exists():snapshot.write_bytes((prior/'report.csv.gz').read_bytes())
  if snapshot.exists():rows.extend(dict(r,kind='earlier_'+r['kind'],raw=str(prior.relative_to(ROOT)),scope='prior independent copies; context only, not a compiler effect')for r in records(snapshot)if r['kind']in ['marginal_price','interleaved_call_price','recipe_attempt','recipe_setup','study_count'])
 if(raw/'source-comparison.json.gz').exists():rows.extend(dict(kind='source_comparison',metric=k,value=v,scope='scale versus untimed64-call fixture; original source body unchanged')for k,v in json.loads(gzip.decompress((raw/'source-comparison.json.gz').read_bytes())).items())
 boots=len(list(raw.rglob('control.rc.gz')));prices=[r for r in rows if r['kind']=='marginal_price'];names=sorted({r['function']for r in rows if r.get('function')and r['kind']in ['admission','compiler_failure','marginal_price']})
 rows.extend(dict(kind='study_count',metric=k,value=v)for k,v in [('KVM_boots',boots),('new_priced_names',len({r['function']for r in prices})),('witnessed_denominator',279)])
 if prices:
  span=lambda key:(min(float(r[key])for r in prices),max(float(r[key])for r in prices));native=span('native_ns_per_call');compiled=span('compiled_ns_per_call');ratios=span('ratio');requests=sum(int(r['value'])for r in rows if r['kind']=='count'and r['metric']=='matched_request_results');boundaries=sum(int(r['value'])for r in rows if r['kind']=='boundary_checks');maximum=max(int(r['batch'])for r in prices)*4//3
  pieces=[f'{"/".join(names)} admits {maximum:,} calls in both copies: {compiled[0]:.3f}–{compiled[1]:.3f}ns compiled versus {native[0]:.3f}–{native[1]:.3f}ns native per call ({ratios[0]:.3f}–{ratios[1]:.3f}x)']
  inner=[r for r in rows if r['kind']=='interleaved_call_price'];clocks=[r['selected']for r in rows if r['kind']=='interleaved_clock_context']
  if inner:
   b=[float(r['ns_per_call'])for r in inner if r['arm']!='native'];n=[float(r['ns_per_call'])for r in inner if r['arm']=='native'];requests+=sum(int(r['value'])for r in rows if r['kind']=='interleaved_count'and r['metric']=='timed_requests');boundaries+=sum(int(r['value'])for r in rows if r['kind']=='interleaved_count'and r['metric']=='boundary_checks');pieces.append(f'untimed interleaved64-call callers give {min(b):.3f}–{max(b):.3f}ns compiled versus {min(n):.3f}–{max(n):.3f}ns native (guest clocks {"/".join(clocks)}; three identical BPF copies per guest)')
  clock_note=('Guest clocks differ; 'if len(set(clocks))>1 else'')+'shared-host load is unisolated.'
  text='; '.join(pieces)+f'. {requests:,} timed requests/{boundaries:,} boundary hashes match; hash equality is finite differential evidence. {boots} KVM boots include source-call and native-recipe readbacks; earlier fixture failures remain in CSV. Original source and immutable tables use full compiler passes. Preparation,hashing,loop and varying transport/control work remain included; {clock_note} Generic extensions/cap2048 versus upstream256,limits unchanged.'
 else:
  failure=next(r for r in rows if r['kind']=='compiler_failure');detail=' The body names a 44-byte scalar object; the caller retains struct ktermios.'if(raw/'contract-body.json.gz').exists()and'prototype or type version'in failure['reason']else'';text=f'{failure["function"]} has an owned writable-input recipe with original immutable baud tables, but independent linking stops: {failure["reason"]}.{detail} Both objects emit; {boots} KVM boots, no admission or price. Host eligibility is not execution coverage; {failure["owner"]} owns this failure. Source instructions and verifier limits are unchanged.'
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000
 text+=' [CSV](results.csv); raw `'+str(raw.relative_to(ROOT))+'/`'+(' and '+', '.join('`'+str(Path(n).relative_to(ROOT))+'/`'for n in plan.get('prior_runs',[]))if plan.get('prior_runs')else'')+'.\n'
 dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
