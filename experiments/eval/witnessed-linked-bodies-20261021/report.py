#!/usr/bin/env python3
"""Retain the exact linked-body failure or measured price, without causal overclaim."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def report(raw,dest=None):
 dest=Path(dest)if dest else HERE;plan=read(raw/'plan.json.gz');state=read(raw/'state.json.gz');derived=ROOT/'.build/wk-whole-kernel/linked-body-readback'/raw.name;spec=importlib.util.spec_from_file_location('linked_body_measurement',HERE.parent/'witnessed-sparse-writes-20261021/report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader);reader.report(raw,derived)
 with(derived/'results.csv').open()as stream:rows=list(csv.DictReader(stream))
 for admission in sorted((raw/'paired').glob('copy-*/admission.csv.gz')):
  with gzip.open(admission,'rt')as stream:statuses=list(csv.DictReader(stream))
  for status in statuses:
   log=admission.parent/(status['arm']+'-verifier.log.gz')
   if status['status']!='admitted'and log.exists():
    text=gzip.decompress(log.read_bytes()).decode();lines=[line for line in text.splitlines()if line.strip()and not line.startswith(('verification time','stack depth','processed '))];rows.append(dict(kind='first_verifier_failure',owner='V types'if'typed write authority'in text else'compiler/verifier',arm=status['arm'],copy=admission.parent.name,raw=str(log.relative_to(ROOT)),message=' | '.join(lines[-3:]),verifier_tail=text[-12000:]))
 counts={r['metric']:r['value']for r in rows if r['kind']=='count'};rows.append(dict(kind='protocol',metric='compiled_unit_bodies',value=True,message=plan['scope']))
 prior=Path(plan['baseline_run']);lineage=[];cursor=prior
 while cursor not in lineage:
  lineage.append(cursor);prior_message=read(cursor/'state.json.gz').get('error','prior outcome')
  if(cursor/'report.csv.gz').exists():
   with gzip.open(cursor/'report.csv.gz','rt')as stream:oldrows=list(csv.DictReader(stream))
   prior_message=next((r['message']for r in oldrows if r['kind']in['first_verifier_failure','verifier_failure']),next((r.get('reason','')for r in oldrows if r['kind']=='compiler_result'and r.get('status')!='ready'),prior_message))
  rows.append(dict(kind='prior_failure',raw=str(cursor.relative_to(ROOT)),message=prior_message))
  if(cursor/'untimed/context.json.gz').exists():rows.append(dict(kind='compiler',metric='prior_source_key',value=read(cursor/'untimed/context.json.gz')['compiler_identity']['source_key'],raw=str(cursor.relative_to(ROOT))))
  old=read(cursor/'plan.json.gz')
  if not old.get('baseline_run'):break
  cursor=Path(old['baseline_run'])
 attempts=[raw]+[p for p in lineage if read(p/'plan.json.gz').get('compiled_unit_bodies')];attempted=0
 for attempt in attempts:
  if(attempt/'paired/state.json.gz').exists():attempted+=read(attempt/'paired/state.json.gz')['KVM_boots']
 rows.extend([dict(kind='count',metric='packaging_attempts',value=len(attempts)),dict(kind='count',metric='all_packaging_KVM_attempts',value=attempted)])
 if state['complete']:
  prices=[float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']!='native'];ratios=[float(r['ratio'])for r in rows if r['kind']=='ratio_native'];outcome=f'BPF costs {min(prices):.3f}–{max(prices):.3f}ns per call, {min(ratios):.3f}–{max(ratios):.3f}x native through16,384 calls'
 else:
  failure=next((r['message']for r in rows if r['kind']=='first_verifier_failure'),next((r['reason']for r in rows if r['kind']=='compiler_result'and r.get('status')!='ready'),state.get('error',state['phase'])));outcome='no price: '+failure
 if(raw/'rerun-controls.json.gz').exists():rows.append(dict(kind='host_control',metric='keep_going_controls',value=read(raw/'rerun-controls.json.gz')['tests'],message='all later stages attempted after a refusal; final exit remains nonzero; no new KVM'))
 text=f'Standard compiled-unit leaf linking, applied before caller binding with '+('prepared-IR composition'if plan.get('compose_ir')else'independent ELF composition')+f', retries the same canonical bprm_stack_limits body and complete408-byte typed-stack recipe: {outcome}. {counts["completed_KVM_boots"]} completed KVM guests ({counts["attempted_KVM_boots"]} attempted), {int(counts["timed_requests"]):,} matching timed requests and {int(counts["boundary_checks"]):,} boundary checks; coverage {counts["coverage_priced_names"]}/279 names. Across {len(attempts)} packaging attempts, {attempted} KVM guests were attempted; compiler keys and first failures remain in the CSV. This changes the compiler snapshot and measurement packaging, so it is not a compiler-only timing delta; Linux source, input cases, loop, hashing and test-API protocol stay fixed. No WK idiom or verifier fix, native fallback or new application-benefit claim. Shared host; canonical generic verifier extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`; prior attempts {', '.join('`'+str(p.relative_to(ROOT))+'/`'for p in lineage)}.\n'
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);payload=stream.getvalue().encode();assert len(payload)<=1_000_000;dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(payload)
 for name,data in [('analysis.md.gz',text.encode()),('report.csv.gz',payload),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(data))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
