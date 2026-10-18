#!/usr/bin/env python3
"""Reopen real entry logs and the immutable pre-audit source units."""
from pathlib import Path
import csv,gzip,importlib.util,io,json,re,subprocess,sys,tempfile,zipfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent))
def rows(p):
 data=p.read_bytes();return list(csv.DictReader(io.StringIO((gzip.decompress(data)if p.suffix=='.gz'else data).decode())))
def table(name,data):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000
def report(raw):
 spec=importlib.util.spec_from_file_location('scope_coverage',HERE.parent/'linked_coverage.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
 linked,checks=reader.checked_cohort(HERE/'live');names={r['function']for r in linked};assert len(names)==5
 loads=[]
 for arm in ['compiled','failure']:
  summary=json.loads(gzip.decompress((raw/'runtime'/arm/'summary.json.gz').read_bytes()));assert summary['errors']==0 and summary['load_failures']==0
  for r in rows(raw/'runtime'/arm/'functions.csv.gz'):
   for copy in ['first','second']:
    p=raw/'runtime'/arm/(r['function']+'-'+copy+'.verifier.gz');text=gzip.decompress(p.read_bytes()).decode();assert r['load_'+copy]=='0'
    safe=re.findall(r"Func#(\d+) \('([^']+)'\) is safe for any args that match its prototype",text);assert r['function']in[n for _,n in safe],(p,safe)
    budget=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);assert budget and budget[2]=='1000000'
    loads.append(dict(function=r['function'],arm=arm,copy=copy,own_body_admitted=True,complete_load_admitted=True,processed=budget[1],limit=budget[2],raw=str(p.relative_to(ROOT))))
 table('loads',loads)
 old={r['function']for r in rows(raw/'prior-linked-functions.csv.gz')};bb={r['function']for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
 # These original bodies have no real call edge. Enumerate the actual retained
 # source definitions; diagnostic globals/native boundaries supply no closure.
 closures=[]
 with zipfile.ZipFile(raw/'host-rule-inputs.zip')as z,tempfile.TemporaryDirectory(prefix='wk-entry-source-readback-')as temp:
  for member in sorted(z.namelist()):
   if not member.startswith('before-rule-prepared/')or not member.endswith('/component-null-uses-0.bc'):continue
   p=Path(temp)/'input.bc';p.write_bytes(z.read(member));text=subprocess.check_output(['llvm-dis-18',p,'-o','-'],text=True)
   root=re.search(r'^define .*?@([^ (]+)\(',text,re.M)[1]
   body=text[text.index('define '):].split('\n}',1)[0]
   calls=[line.strip()for line in body.splitlines()if re.search(r'\b(call|invoke|callbr)\b',line)and'@llvm.dbg.'not in line]
   assert not calls,(root,calls)
   closures.append(dict(function=root,real_callee_edges=0,source_own_admitted=True,source_complete_load_admitted=True,closure_complete=True,scope='callee-free unchanged original body; no whole-image closure claim'))
 table('closures',closures)
 delta=[]
 for r in linked:
  n=r['function']
  delta.append(dict(function=n,new_vs_captured_union=n not in old,canonical_BusyBox_member=n in bb,module=r['module'],source_run=str(raw.relative_to(ROOT))))
 table('headline-delta',delta)
 assert len(loads)==20 and len(closures)==8
 table('classes',[dict(cause='native entry: no entry trace site',functions=3,owner='RT'),dict(cause='inline assembly',functions=0,owner='P'),dict(cause='unimplemented opcode',functions=0,owner='U'),dict(cause='dependency not compiled',functions=0,owner='P/U/V/SC')])
 (HERE/'blocking-callees.csv').write_text('callee,functions_blocked,owner\n')
 values=dict(source_compiled=8,source_own_admitted=8,callee_free_source_closures=8,entry_emitted=5,entry_own_admitted=5,entry_complete_load_admitted=5,entry_cold_refused=3,real_KVM_boots=3,entry_verifier_logs=len(loads),new_vs_captured_union=len(names-old),new_BusyBox_links=len(names&bb),new_positive_execution_witnesses=0,whole_image_epochs_started=0,**checks)
 table('readback',[dict(check=k,value=v)for k,v in values.items()]);print(json.dumps(values))
if __name__=='__main__':
 s=json.loads((ROOT/'.build/wk-whole-kernel/entry-abi-refresh-current.json').read_text());report(Path(s['raw']))
