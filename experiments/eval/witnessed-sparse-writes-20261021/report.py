#!/usr/bin/env python3
"""Keep the first sparse-write compiler/verifier failure or the actual paired price."""
import argparse,csv,gzip,io,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def record(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;plan=record(raw/'plan.json.gz');state=record(raw/'state.json.gz');rows=[];paired=raw/'paired';boots=record(paired/'state.json.gz')['KVM_boots']if(paired/'state.json.gz').exists()else 0;completed=len([p for p in paired.glob('copy-*/control.rc.gz')if gzip.decompress(p.read_bytes()).strip()==b'0']);ok=False
 if(raw/'commands.json.gz').exists():rows.extend(dict(kind='stage',**r)for r in record(raw/'commands.json.gz'))
 rows.append(dict(kind='whole_image_context',function=plan['function'],source_run=plan['source_run'],own_admitted=plan['source_own_admitted'],closure_complete=plan['source_closure_complete'],instructions=plan['source_instructions']))
 if(raw/'untimed/context.json.gz').exists():rows.append(dict(kind='compiler',metric='source_key',value=record(raw/'untimed/context.json.gz')['compiler_identity']['source_key']))
 if(raw/'untimed/manifest.csv.gz').exists():rows.extend(dict(kind='compiler_result',**r)for r in table(raw/'untimed/manifest.csv.gz'))
 if state['complete']and completed==2 and record(paired/'state.json.gz')['complete']:
  derived=ROOT/'.build/wk-whole-kernel/sparse-writes-readback'/raw.name;r=subprocess.run([sys.executable,HERE.parent/'witnessed-tnum-paired-20261020/report.py',paired,'--report-dir',derived],cwd=ROOT,capture_output=True);(raw/'fresh-child-reader.log.gz').write_bytes(gzip.compress(r.stdout+r.stderr));r.check_returncode()
  with(derived/'results.csv').open()as stream:detail=list(csv.DictReader(stream))
  rows.extend(v for v in detail if v['kind']!='count');counts={v['metric']:v['value']for v in detail if v['kind']=='count'};ok=True
  for copy in ['1','2']:
   native=float(next(v['ns_per_call']for v in detail if v['kind']=='call_price'and v['arm']=='native'and v['copy']==copy))
   for v in detail:
    if v['kind']=='call_price'and v['copy']==copy and v['arm']!='native':rows.append(dict(kind='ratio_native',copy=copy,arm=v['arm'],ratio=float(v['ns_per_call'])/native))
 else:counts={}
 for label,run in [('canonical',raw)]+([('lowered-unit-diagnostic',Path(plan['prior_run']))]if plan.get('prior_run')else[]):
  for log in sorted((run/'paired').glob('copy-*/*-verifier.log.gz')):
   lines=gzip.decompress(log.read_bytes()).decode().splitlines()
   if any('invalid args' in line or 'requires the matching BTF' in line or 'type tag is not supported' in line or 'only read is supported' in line for line in lines):rows.append(dict(kind='verifier_failure',source_kind=label,raw=str(log.relative_to(ROOT)),copy=log.parent.name,verifier_excerpt='\n'.join(lines),message=' | '.join(lines[:2]),owner='V types',class_name='static-function type tag / writable pointer'if any('type tag is not supported'in line for line in lines)else'typed pointer argument'))
  if label=='lowered-unit-diagnostic':rows.append(dict(kind='diagnostic',source_kind=label,raw=str(run.relative_to(ROOT)),attempted_KVM_boots=record(run/'paired/state.json.gz')['KVM_boots'],scope='previously lowered unit; excluded from native-source measurements'))
 if state.get('error'):
  message=state['error'];rows.append(dict(kind='actual_failure',stage=state.get('failed_stage',state['phase']),message=message))
  if(paired/'failure.log.gz').exists():rows.append(dict(kind='actual_failure',stage='paired',message=gzip.decompress((paired/'failure.log.gz').read_bytes()).decode()[-5000:]))
 baseline=plan.get('baseline_priced_names',19)
 for metric,value in [('attempted_KVM_boots',boots),('completed_KVM_boots',completed),('timed_requests',counts.get('timed_requests',0)),('boundary_checks',counts.get('boundary_checks',0)),('stock_JIT_source_calls',sum(1 for v in rows if v['kind']=='stock_jit_call')),('new_priced_names',int(ok)),('coverage_priced_names',baseline+int(ok)),('coverage_denominator',279),('complete',state['complete'])]:rows.append(dict(kind='count',metric=metric,value=value))
 if ok:
  b=[float(v['ns_per_call'])for v in rows if v['kind']=='call_price'and v['arm']!='native'];n=[float(v['ns_per_call'])for v in rows if v['kind']=='call_price'and v['arm']=='native'];ratios=[float(v['ratio'])for v in rows if v['kind']=='ratio_native'];result=f'{min(b):.3f}–{max(b):.3f}ns BPF versus {min(n):.3f}–{max(n):.3f}ns native per call ({min(ratios):.3f}–{max(ratios):.3f}x), through 16,384 calls'
 else:
  failure=next((v['message']for v in rows if v['kind']=='verifier_failure'and v['source_kind']=='canonical'),state.get('error',state['phase']))
  result='no new price: '+failure
 text=f'Witnessed bprm_stack_limits, selected from original canonical IR with a complete 408-byte typed stack object and fixed argc/envc, stack-top and resource-limit cases: {result}. {completed} completed KVM guests ({boots} attempted), {int(counts.get("timed_requests",0)):,} matching timed requests and {int(counts.get("boundary_checks",0)):,} boundary checks; coverage remains {baseline+int(ok)}/279 priced names. The frozen compiler receives the original body; only the benchmark accepts pure min/max intrinsics, initializes inputs and hashes written bytes. No idiom or verifier fix. {('V types owns the typed-argument rejection. ')if any(v['kind']=='verifier_failure'and v['source_kind']=='canonical'for v in rows)else''} {('Earlier lowered-unit diagnostic also rejected one guest and is excluded from native pricing. ')if plan.get('prior_run')else''}Shared host, canonical generic verifier extensions/cap2,048 versus upstream256; whole-kernel execution unmeasured. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`{('; diagnostic `'+str(Path(plan['prior_run']).relative_to(ROOT))+'/`')if plan.get('prior_run')else''}.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
