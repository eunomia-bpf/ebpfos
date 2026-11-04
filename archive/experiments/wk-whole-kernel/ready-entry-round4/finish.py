#!/usr/bin/env python3
"""Publish small real-run extracts and verify compressed derived-input replay."""
from pathlib import Path
from collections import Counter
import csv,gzip,hashlib,json,re,subprocess,sys,zipfile

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
STATE=ROOT/'.build/wk-whole-kernel/ready-entry-round4-current.json'
sys.path.insert(0,str(HERE.parent));import linked_coverage

def table(name,data):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def main():
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw'])
 q=subprocess.run([sys.executable,str(HERE/'report.py'),'--raw',str(raw)],capture_output=True)
 (raw/'report-result.json.gz').write_bytes(gzip.compress(q.stdout+q.stderr,mtime=0));assert q.returncode==0,q.stderr
 counts=json.loads(q.stdout)
 functions,metrics=linked_coverage.checked_cohort(HERE/'live')
 ready={r['function']:r for r in json.loads((w/'ready.json').read_text())}
 locations=[]
 for r in functions:
  item=ready[r['function']];folder=Path(item['object']).parent
  locations.append(dict(function=r['function'],object_member='build/'+str(Path(item['object']).relative_to(w)),fields_member='build/'+str(Path(item['fields']).relative_to(w)),ir_member='build/'+str((folder/'component-final.bc').relative_to(w))))
 table('retained-artifacts',locations)
 (raw/'current-functions.json.gz').write_bytes(gzip.compress(json.dumps([ready[r['function']]for r in functions]).encode(),mtime=0))
 keep=[]
 for folder in [w/'source',w/'intake/units',w/'runtime/runtime-build']:
  keep.extend(p for p in folder.rglob('*')if p.is_file()and not p.is_symlink()and '__pycache__'not in p.parts)
 for item in ready.values():
  for name in ['component.o','component-final.bc','fields.tsv','entry-sites.json','native-abi.json']:
   p=Path(item['object']).parent/name
   if p.is_file():keep.append(p)
 for p in Path(s['prepare_work']).rglob('*'):
  if p.is_file()and not p.is_symlink()and p.name in ['native.def','manifest.json.gz','source-types.csv','original-fields.tsv','source-fields.tsv']:keep.append(p)
 keep.extend(w/n for n in ['compiled-imports','providers.json.gz','offers.csv','ready.json','baseline.json','runtime-inputs.json','busybox.csv'])
 for p in HERE.glob('*.py'):
  target=w/'source'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes());keep.append(target)
 # Preserve the exact common orchestration reader too; no canonical input is archived.
 for name in ['run.py','report.py','test_report.py']:
  p=HERE.parent/'ready-entry-round3'/name;target=w/'source'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes());keep.append(target)
 for name in ['report.py','verifier_diagnostics.py','retention.py','native_dependencies.py']:
  p=HERE.parent/name;target=w/'source'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes());keep.append(target)
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(set(keep)):z.write(p,'build/'+str(p.relative_to(w)))
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  assert not z.testzip()
  for name in z.namelist():assert z.read(name)==(w/name.removeprefix('build/')).read_bytes()
  members=len(z.namelist())
  for item in locations:
   for kind in ['object','fields','ir']:
    name=item[kind+'_member'];assert z.read(name)==(w/name.removeprefix('build/')).read_bytes()
 q=subprocess.run([sys.executable,str(HERE/'report.py'),'--raw',str(raw),'--out',str(w/'result-readback')],capture_output=True);assert q.returncode==0,q.stderr
 for p in(w/'result-readback').glob('*.csv'):assert p.read_bytes()==(HERE/p.name).read_bytes()
 assert len(list((w/'result-readback').glob('*.csv')))==9
 tests=[HERE/'test_run.py',HERE.parent/'ready-entry-round3/test_report.py',HERE.parent/'test_linked_coverage.py']
 control_methods=0
 for test in tests:
  q=subprocess.run([sys.executable,str(test)],capture_output=True)
  (raw/(test.parent.name+'-'+test.stem+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(rc=q.returncode,new_KVM_calls=0)).encode()+b'\n'+q.stdout+q.stderr,mtime=0));assert q.returncode==0,q.stderr
  control_methods+=int(re.search(rb'Ran (\d+) tests?',q.stderr)[1])
 table('replay-readback',[dict(check='compressed replay members match',actual=members,passed=True,new_KVM_calls=0),dict(check='runtime tables reproduce',actual=9,passed=True,new_KVM_calls=0),dict(check='checked final object/field/IR files match',actual=3*len(functions),passed=True,new_KVM_calls=0),dict(check='matched decoded entry-byte records',actual=metrics['entry_byte_checks'],passed=True,new_KVM_calls=0),dict(check='host runner/attribution/union control methods',actual=control_methods,passed=True,new_KVM_calls=0)])
 image=ROOT/'results/rt-cpu-arrivals-20261017-01/execution-image'
 table('identities',[dict(role=role,path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for role,p in [('execution-image',image/'bzImage'),('native-BTF',image/'vmlinux'),('compiled-imports',w/'compiled-imports')]])
 result=list(csv.DictReader((HERE/'per-function.csv').open()));delta=list(csv.DictReader((HERE/'headline-delta.csv').open()));classes=list(csv.DictReader((HERE/'classes.csv').open()));sampled=[r for r in functions if r.get('execution_hits','').isdigit()and int(r['execution_hits'])>0]
 totals=dict(new_whole=sum(r['new_vs_captured_union']=='True'for r in delta),new_scheduler=sum(r['new_vs_captured_union']==r['scheduler']=='True'for r in delta),new_BusyBox=sum(r['new_vs_captured_union']==r['canonical_BusyBox_member']=='True'for r in delta),new_VFS=sum(r['new_vs_captured_union']=='True'and next(p['source']for p in result if p['function']==r['function']).startswith('kernel-src/fs/')and next(p['source']for p in result if p['function']==r['function']).count('/')==2 for r in delta))
 table('result-summary',[dict(metric=k,value=v)for k,v in {**counts,**totals,'positive_sampled_functions':len(sampled),'entry_byte_checks':metrics['entry_byte_checks'],'replay_members':members}.items()])
 text=(HERE/'analysis.md').read_text().split('\n## Actual result',1)[0]
 names=', '.join('`'+r['function']+'`'for r in functions)
 causes='; '.join(r['cause']+' '+r['functions']+' ('+r['owner']+')'for r in classes if int(r['functions']))
 text+=f'''\n## Actual result\n\n**+{totals['new_whole']} whole-image /+{totals['new_scheduler']} scheduler /+{totals['new_VFS']} VFS-core /+{totals['new_BusyBox']} canonical BusyBox names** versus the captured union. [Checked functions](live/functions.csv):{names}. [Three real KVM arms](live/arms.csv) retain normal activation and forced rollback with {metrics['entry_byte_checks']} matched decoded entry-byte records and zero controller errors. The single canonical headline deduplicates these receipts against other lanes;this scoped gain is not a claim that every union member is simultaneously resident. [Workload blocks and partial tails](live/workload.csv) retain the actual native comparisons;truncated tails receive no equality credit.\n\n[Actual source/entry verdicts](per-function.csv):{counts['selected']} source-own/full-load-admitted originals,{counts.get('emitted',counts['offered'])} emitted entry objects,{counts['offered']} runtime offers after the exact-object failure filter,{counts.get('runtime_withheld',0)} withheld failed versions,{counts['complete_entry_loads']} complete entry loads,{counts['entry_own']} own-body outcomes,and {counts['load_logs']} actual copy/arm load logs. [Per-subprogram attribution](per-subprogram.csv) retains named safe bodies separately from roots not independently checked before a caller/attachment refusal. Real compiled bodies and checked native calls remain distinct;**all-eBPF closure is unestablished**. [Cause-only ranking](classes.csv):{causes}. Inline assembly,unimplemented opcode and dependency-not-compiled retain explicit rows;[uncompiled-callee ranking](blocking-callees.csv) applies only to this source-admitted intake.\n\n[BusyBox first stops](busybox-first-stop-delta.csv) retain each selected path's prior saved source cause and instruction against the current entry stop. These different source/entry recipes are not a causal compiler advance/regression comparison. [Membership and headline delta](headline-delta.csv) are derived from the original inventory/trace rather than copied cohort labels. {len(sampled)} sampled functions have positive compiled-entry counts;unsampled or zero-count names receive no individual execution credit. No per-call cost,switching pause or changed-version benefit is measured in this intake.\n\n[Identities](identities.csv) retain the actual image/BTF/compiler bytes and committed runtime source pin `{s['runtime_revision']}`. [Compressed replay readback](replay-readback.csv) checks{members} archive members,reproduces all9 diagnostic CSVs and matches{3*len(functions)} final checked object/field/IR files;{control_methods} host control methods pass. The compressed per-function table is published in this raw. Derived replay inputs are compressed;canonical inputs stay in place. Rebuildable units/load objects and the older pushed full scoped raw retire only after this analysis and extracts are pushed.\n\nThis applies the existing product compiler/linker to the fresh whole-image frontier and moves the headline. **PoC8 remains unaccepted**:ordinary-call slowdown,global pause,closed component prerequisites and useful changed-version behavior remain open;no further profile variant is started.\n'''
 (HERE/'analysis.md').write_text(text)
 s.update(phase='real entries checked; compressed result/readback verified; publication pending',result=totals,replay_members=members);STATE.write_text(json.dumps(s));print(json.dumps(dict(**counts,**totals)))

if __name__=='__main__':main()
