"""Freeze consumed evidence, replay its reader and publish bounded key data."""
from pathlib import Path
import csv,gzip,hashlib,importlib.util,json,re,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import rows,table
state=json.loads((ROOT/'.build/wk-whole-kernel/named-file-costs-current.json').read_text());raw=Path(state['raw']);build=Path(state['build'])
spec=importlib.util.spec_from_file_location('file_costs',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
result=reader.report(raw/'with-sites',HERE)
primary={stem+'.csv':hashlib.sha256((HERE/(stem+'.csv')).read_bytes()).hexdigest()
         for stem in reader.PRIMARY_TABLES}
closure=[];disassembly={}
originals=list(csv.DictReader(Path('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv').open(),delimiter='\t'))
for name in reader.NAMES:
 row=next(r for r in originals if r['function']==name)
 assert row['internal_callees']==''and all(row[k]=='0'for k in ['donor_calls','indirect_calls','asm_sites'])
 undefined=subprocess.check_output(['llvm-nm-18','--undefined-only',str(build/(name+'.o'))],text=True);assert not undefined.strip()
 dis=subprocess.check_output(['llvm-objdump-18','-d',str(build/(name+'.o'))],text=True)
 # Inspect the real root body separately from its normal load-only caller.
 root=dis.split('<'+name+'>:',1)[1].split('Disassembly of section syscall:')[0]
 assert not re.search(r'\bcall\b',root)
 disassembly[name]=dis
 closure.append(dict(function=name,compiled=1,own_body_admitted=1,closure_complete=1,original_internal_callees=0,original_external_calls=0,original_indirect_calls=0,original_assembly_sites=0,undefined_object_symbols=0,root_call_instructions=0,recipe='scoped unchanged leaf; not a whole-image closure census'))
table(HERE,'leaf-closure',closure)
(raw/'leaf-disassembly.json.gz').write_bytes(gzip.compress(json.dumps(disassembly).encode(),mtime=0))
first=raw/'kvm/counted/server'
counts=rows(first/'call-counts.csv.gz');assert sum(int(r['calls'])for r in counts)==532720
table(HERE,'initial-attempt',[dict(KVM_boots=4,jobs=960,counted_compiled_calls=532720,entry_byte_rows=len(rows(first/'entry-bytes.csv.gz')),cost_credit=0,scope='metadata-incomplete attempt retained; not mixed with primary priced cohort')])
table(HERE,'tool-identities',[dict(path=str(p.relative_to(build)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for p in [*sorted((build/'tools').iterdir()),build/'function-link',build/'function-measure',build/'manager.o',build/'observer.o']if p.is_file()])
costs=[]
for directory in [raw,raw/'with-sites']:
 for p in sorted(directory.glob('*-host.json.gz')):
  r=json.loads(gzip.decompress(p.read_bytes()));costs.append(dict(stage=str(p.relative_to(raw)),elapsed_ns=r['elapsed_ns'],clock=r['clock'],scope='actual guest launch/export; not switching pause or isolated compilation'))
for p in sorted(raw.glob('*.json.gz')):
 try:r=json.loads(gzip.decompress(p.read_bytes()).split(b'\n',1)[0])
 except (ValueError,UnicodeDecodeError):continue
 if 'elapsed_ns'in r:costs.append(dict(stage=p.name,elapsed_ns=r['elapsed_ns'],clock=r.get('clock','CLOCK_MONOTONIC_RAW'),scope='recorded current preparation stage only; unrecorded intake/repair gaps excluded; stages overlap'))
table(HERE,'host-costs',costs)
bundle=raw/'readers.zip'
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED)as z:
 for p in [HERE/'report.py',ROOT/'runtime/measure/measurement.py']:
  z.write(p,str(p.relative_to(ROOT)))
 z.writestr('runtime/__init__.py','')
with tempfile.TemporaryDirectory()as d:
 view=Path(d);target=view/'tables'
 with zipfile.ZipFile(bundle)as z:z.extractall(view)
 command=[sys.executable,str(view/'experiments/eval/named-file-costs/report.py'),str(raw/'with-sites'),str(target)]
 p=subprocess.run(command,capture_output=True,cwd=view)
 (raw/'independent-replay.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr,mtime=0));p.check_returncode()
 replay=[]
 for name,expected in primary.items():
  actual=hashlib.sha256((target/name).read_bytes()).hexdigest();assert actual==expected,name
  replay.append(dict(table=name,sha256=actual,result='byte-identical',compiler_calls=0,KVM_calls=0))
table(HERE,'independent-readback',replay)
archive=raw/'replay-inputs.zip';members=[]
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
 for p in sorted(build.rglob('*')):
  if not p.is_file():continue
  # Rebuildable intermediate IR is not another retained copy of image input.
  if p.suffix=='.bc'and p.parent.name not in ['named-units-current-abi']:continue
  name='build/'+str(p.relative_to(build));data=p.read_bytes();z.writestr(name,data);members.append(dict(member=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 for p in HERE.glob('*.py'):z.write(p,'reader/'+p.name)
 z.write(HERE/'workload.c','reader/workload.c')
with zipfile.ZipFile(archive)as z:
 assert z.testzip()is None
 for r in members:assert hashlib.sha256(z.read(r['member'])).hexdigest()==r['sha256'],r['member']
table(HERE,'archive-summary',[dict(archive=str(archive.relative_to(ROOT)),bytes=archive.stat().st_size,retained_build_members=len(members),CRC='pass',all_member_SHA256='equal',canonical_copies=0)])
table(HERE,'research-questions',[dict(question=q,result=r,limitation=l)for q,r,l in [
 ('coverage','3 compiled /3 own-admitted /3 leaf closures complete; three already linked originals','0 new linked names; whole-image closure unmeasured'),
 ('overhead','3 matched syscall windows and BusyBox dd; same raw monotonic clock','complete syscalls/application; no binding-only cost'),
 ('switching','cold/warm/restoration API walls and actual direct entry bytes','no isolated pause or graph reclamation bound'),
 ('safety','960 jobs/2880 controls; counts match actual activation; normal limits','bounded leaf semantics; no state migration or arbitrary-context proof'),
 ('usefulness','unchanged BusyBox dd ratio1.033x native','no application speedup; no policy proposal or agent keep decision')]])
state['phase']='eight KVM boots; primary four-arm extraction and independent replay complete; publication pending'
(ROOT/'.build/wk-whole-kernel/named-file-costs-current.json').write_text(json.dumps(state));print(json.dumps(dict(**result,all_KVM_boots=8,primary_replayed_tables=len(replay),archive_bytes=archive.stat().st_size)),flush=True)
