#!/usr/bin/env python3
"""Keep required-object hypothesis, actual refusals and completed prices distinct."""
import argparse,csv,gzip,importlib.util,io,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def report(raw,destination=None):
 dest=Path(destination)if destination else HERE;spec=importlib.util.spec_from_file_location('required_object_base',HERE.parent/'witnessed-linked-bodies-20261021/report.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base);base.report(raw,dest)
 with(dest/'results.csv').open()as stream:rows=list(csv.DictReader(stream))
 rows.append(dict(kind='selection',metric='expected_boundary_change',value='mandatory source accesses now require a non-NULL typed object at the compiled interface; the previous bprm attempt rejected fixed memory erasing typed write authority; same source,408-byte object,inputs and packaging; no isolated causal-commit claim'))
 cursor=raw;visited=set()
 while cursor not in visited:
  visited.add(cursor);identity=cursor/'compiler-snapshot/identity.json.gz'
  if identity.exists():
   context=json.loads(gzip.decompress(identity.read_bytes()))
   for key in ['source_key','source_key_after']:rows.append(dict(kind='snapshot',metric=key,value=context.get(key,'not recorded'),raw=str(cursor.relative_to(ROOT))))
  previous=json.loads(gzip.decompress((cursor/'plan.json.gz').read_bytes())).get('baseline_run')
  if not previous:break
  cursor=Path(previous)
 prior=Path(json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()))['baseline_run']);same=[]
 for phase in ['untimed/0.o.gz','paired/older.o.gz']:
  current,previous=raw/phase,prior/phase
  if current.exists()and previous.exists():
   a,b=gzip.decompress(previous.read_bytes()),gzip.decompress(current.read_bytes());equal=a==b;same.append(equal);rows.append(dict(kind='artifact_comparison',phase=phase,prior_bytes=len(a),current_bytes=len(b),byte_equal=equal,prior_source=str(previous.relative_to(ROOT)),source=str(current.relative_to(ROOT))))
 counts={r['metric']:r['value']for r in rows if r['kind']=='count'};ready=any(r['kind']=='compiler_result'and r['status']=='ready'for r in rows);prices=[float(r['ns_per_call'])for r in rows if r['kind']=='call_price'and r['arm']!='native']
 first=next((r['message']for r in rows if r['kind']=='first_verifier_failure'),next((r.get('message','preparation stopped')for r in rows if r['kind']=='actual_failure'),'no completed price'))
 outcome=f'{min(prices):.3f}–{max(prices):.3f}ns/call including preparation,loop,hashing and test API'if prices else'no new price: '+first
 build='compiles'if ready else'stops before a compiled measurement'
 owner=next((r.get('owner','')for r in rows if r['kind']=='first_verifier_failure'),'');ownership=f'Current refusal owner: {owner}. 'if not prices and owner else''
 text=f'The unchanged bprm_stack_limits body {build} with the complete 408-byte owned object through the refreshed required-object compiler: {outcome}. KVM attempts: {counts["attempted_KVM_boots"]}; completed guests: {counts["completed_KVM_boots"]}; {int(counts["timed_requests"]):,} matching timed requests and {counts["boundary_checks"]} boundary checks; {counts["coverage_priced_names"]}/279 names have historical prices. Across {counts["packaging_attempts"]} linked attempts, {counts["all_packaging_KVM_attempts"]} KVM guests were attempted. The CSV retains compiler keys before/after freezing and every first refusal. {ownership} Source, input cases and linking/composition procedure stay fixed; concurrent compiler work prevents single-commit attribution. No WK idiom/verifier fix or application-benefit claim. Shared host, generic extensions/cap2,048 versus upstream256. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'

 if len(same)==2 and all(same):text=text.replace(' Source, input cases', ' The generated and loaded BPF ELF objects are byte-identical to the preceding attempt. Source, input cases')
 fields=list(dict.fromkeys(key for row in rows for key in row));stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);data=stream.getvalue().encode();assert len(data)<=1_000_000 and len(text.strip().splitlines())==1;(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-required-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
