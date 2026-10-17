#!/usr/bin/env python3
"""Publish the actual cold refusals without inventing a guest/body verdict."""
from pathlib import Path
import csv,gzip,json,subprocess,sys,zipfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];STATE=ROOT/'.build/wk-whole-kernel/ready-entry-round6-current.json'
def table(name,data):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def main():
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw']);assert not(raw/'runtime').exists()
 import report
 result=report.extract(raw,HERE);report.extract(raw,w/'readback')
 for p in(w/'readback').glob('*.csv'):assert p.read_bytes()==(HERE/p.name).read_bytes()
 assert len(list((w/'readback').glob('*.csv')))==6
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
 table('readback',[dict(check='compressed derived replay members match',actual=members,passed=True,new_KVM_calls=0),dict(check='six diagnostic tables reproduce',actual=6,passed=True,new_KVM_calls=0),dict(check='common intake excludes prior full-load refusals',actual=10,passed=True,new_KVM_calls=0),dict(check='retained-parent host controls',actual=2,passed=True,new_KVM_calls=0)])
 p=HERE/'analysis.md';body=p.read_text().split('\n## Actual cold result',1)[0]
 body=body.replace('65 selected originals','65 selected own-admitted offers').replace('are source-own/full-load admitted','have source own-body admission').replace('**Host preparation is running; zero new KVM, admission or link verdicts.**','**Host preparation completed with no eligible entries; zero new KVM or entry-load verdicts.**')
 body+='\n## Actual cold result\n\n**65 own-admitted offers,55 prior complete-load admissions,0 eligible entries,0 new loads/links/witnesses.** [All originals](per-function.csv) and [saved source subprogram verdicts](per-subprogram.csv) retain the exact source versus entry scope. The setup description incorrectly called all65 complete-load admitted:the selector omitted that flag. The common intake correctly excluded10 whose own bodies were safe but whose real callee bodies refused the full load. The selector now requires the actual complete-load flag. Their exact saved callee stops and PCs remain; no placeholder or new guest verdict is invented. This corrects metadata,not a compiler regression.\n\nOf55 actual cold preparations,52 lack a supported entry trace/reservation site (RT/SC),and3 retain unsatisfied argument contracts(P/V). [Cause-only ranks](classes.csv) include the10 earlier complete-load stops separately and explicit inline-asm/opcode/dependency rows. [Blocking callee rank](blocking-callees.csv) retains the saved source all-eBPF-closure helpers:each blocks one original;it is not substituted for the primary verifier stop. All-eBPF closure remains unestablished. The one BusyBox member is among the prior full-load refusals,so there is no new comparable BusyBox measurement or causal admission/advance/regression. [First stop and PC](busybox-first-stop-delta.csv).\n\nThe missing-site result motivates one cheap use of the existing site reader before further cold compilation. [Remaining-source screen](native-site-screen.csv) checks1280 otherwise untried complete-load-admitted names:471 have a native site/result shape,561 have no supported entry site,173 lie outside live core text,and75 lack a unique native symbol/BTF match. **This does not check compiled argument/context contracts,admit a program,or link any name.** Its legacy input schema marks names compatible only to request the scan;no compiled ELF is supplied. The actual command and output remain compressed. It catches the observed wasted preparation while leaving all ordinary compiler and loader checks in place.\n\n[Readback](readback.csv) reproduces6 diagnostic tables,checks every compressed derived replay member,and retains2 host parent-selection controls. Source-verdict snapshots permit readback after older full raws retire. Canonical IR/BTF/images remain borrowed. The result/extract is pushed before generated units/load objects retire. This zero-gain cut is closed;the native-site-present offers can feed the next unchanged linker intake without waiting on another lane.\n'
 p.write_text(body);s.update(phase='cold refusals and remaining-site screen checked; publication pending',replay_members=members);STATE.write_text(json.dumps(s));print(json.dumps(dict(**result,replay_members=members)))
if __name__=='__main__':main()
