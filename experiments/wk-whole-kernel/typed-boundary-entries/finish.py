#!/usr/bin/env python3
"""Publish the actual cold refusals without inventing a guest/body verdict."""
from pathlib import Path
import csv,gzip,json,subprocess,sys,zipfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];STATE=ROOT/'.build/wk-whole-kernel/typed-boundary-entries-current.json'
def table(name,data):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def main():
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw']);prepared=list(csv.DictReader((HERE/'preparation.csv').open()));assert len(prepared)==2 and all(r['status']=='native'and r['reason'].startswith('native-entry: emitted_native_contract_argument_')for r in prepared)
 assert not(raw/'runtime').exists()
 rows=[dict(function=r['function'],source_compiled=1,source_own_admitted=1,source_complete_load_admitted=1,entry_own_verdict='not measured',complete_entry_load='not loaded',closure_complete='unestablished',linked_in_place=0,stage='cold preparation',cause='native_entry: argument contract unavailable',argument=r['reason'].rsplit('_',1)[1],owner='P/V',instruction='',new_KVM_calls=0)for r in prepared]
 table('per-function',rows);table('runtime-refusals',[dict(function=r['function'],stage=r['stage'],cause=r['cause'],owner=r['owner'],instruction='',processed='',stop_subprogram='',source_scope=str(raw.relative_to(ROOT)/'prepare'))for r in rows]);table('classes',[dict(cause=c,functions=n,owner=o)for c,n,o in [('native_entry: argument contract unavailable',2,'P/V'),('assembly: inline asm',0,'P'),('codegen: unimplemented opcode',0,'U'),('dependency not compiled',0,'P/U/V/SC')]]);table('blocking-callees',[dict(callee='<none observed uncompiled>',functions_blocked=0,scope='actual source-admitted intake; native caller/argument contract remains open')]);table('summary',[dict(metric=k,value=v)for k,v in dict(source_compiled=2,source_own_admitted=2,source_complete_load_admitted=2,entry_objects_eligible=0,entry_loads=0,new_links=0,new_witnesses=0,new_KVM_calls=0).items()])
 (raw/'per-function.csv.gz').write_bytes(gzip.compress((HERE/'per-function.csv').read_bytes(),mtime=0))
 keep=[]
 for folder in [w/'source',w/'intake/units']:
  keep.extend(p for p in folder.rglob('*')if p.is_file()and not p.is_symlink()and '__pycache__'not in p.parts)
 for p in Path(s['prepare_work']).rglob('*'):
  if p.is_file()and not p.is_symlink()and p.name in ['component.o','component-final.bc','fields.tsv','entry-sites.json','native-abi.json','native.def','original-fields.tsv','source-fields.tsv']:keep.append(p)
 keep.extend(w/n for n in ['compiled-imports','providers.json.gz','offers.csv','ready.json','baseline.json'])
 for p in HERE.glob('*.py'):
  dest=w/'source'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes());keep.append(dest)
 with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(set(keep)):z.write(p,'build/'+str(p.relative_to(w)))
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  assert not z.testzip()
  for n in z.namelist():assert z.read(n)==(w/n.removeprefix('build/')).read_bytes()
  members=len(z.namelist())
 q=subprocess.run([sys.executable,str(HERE/'test_run.py')],capture_output=True);assert q.returncode==0,q.stderr;(raw/'host-controls.json.gz').write_bytes(gzip.compress(q.stdout+q.stderr,mtime=0))
 table('readback',[dict(check='compressed derived replay members match',actual=members,passed=True,new_KVM_calls=0),dict(check='cold refusals attributed before any entry load',actual=2,passed=True,new_KVM_calls=0),dict(check='retained-parent host controls',actual=2,passed=True,new_KVM_calls=0)])
 p=HERE/'analysis.md';body=p.read_text().split('\n## Actual cold result',1)[0];body+='''\n## Actual cold result\n\n**Two source-own/full-load admissions,zero eligible native entries,zero new entry loads/links/witnesses.** `dyn_event_seq_show`refuses emitted argument1;`nsfs_put_data`refuses argument0. [Per-function verdicts](per-function.csv),[cause-only class](classes.csv). Their native interfaces retain opaque inputs while the compiled bodies need checked object arguments;the cold linker preserves that obligation. Neither source admission supplies a native-caller contract. These are pre-load entry refusals,not rejected own-body checks or causal verifier regressions. No placeholder,added field permission,new KOperation,entry exemption or guest rerun.\n\nThe [uncompiled-callee row](blocking-callees.csv) observes none;the unresolved native-argument obligation belongs to P/V. Inline asm,unimplemented opcode and dependency-not-compiled are explicit0. [Replay readback](readback.csv) checks the retained derived source/compiler/input archive and both host parent-selection controls. The compressed per-function table is in this raw. Canonical inputs remain borrowed;generated units and the temporary derived source offers retire after the analysis/extract push. U's later committed661-body result has10 unlinked-name offers in its own active runtime step;none is silently counted here.\n''';p.write_text(body);s.update(phase='two cold refusals checked; result/replay publication pending',replay_members=members);STATE.write_text(json.dumps(s));print(json.dumps(dict(source_admitted=2,entry_eligible=0,new_KVM_calls=0,replay_members=members)))
if __name__=='__main__':main()
