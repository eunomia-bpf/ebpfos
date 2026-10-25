"""Retire this owned build after its exact analysis and CSVs reach origin."""
from pathlib import Path
import gzip,importlib.util,json,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import locked,submit_locked
from runtime.measure.measurement import table,table_rows
spec=importlib.util.spec_from_file_location('retirement',HERE.parent/'named-file-costs/retire.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
state_path=ROOT/'.build/wk-whole-kernel/task-select-timing-current.json'
state=json.loads(state_path.read_text());raw=Path(state['raw']);build=Path(state['build'])
while build.exists():
 try:checked=module.pushed(HERE)
 except Exception as error:
  (raw/'retirement-wait.json.gz').write_bytes(gzip.compress(json.dumps(dict(reason=str(error))).encode(),mtime=0));time.sleep(15);continue
 with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
  assert z.testzip()is None
  for p in build.rglob('*'):
   if p.is_file():assert z.read('build/'+str(p.relative_to(build)))==p.read_bytes(),p
 record=module.remove(build,'pushed rebuildable owned cost build; exact derived archive retained')
 if record:
  (raw/'build-retirement.json.gz').write_bytes(gzip.compress(json.dumps(dict(record=record,pushed_files=checked)).encode(),mtime=0))
  with locked(ROOT)as phase:
   rows=table_rows(HERE,'retirement');rows.append(record);table(HERE,'retirement',rows)
   analysis=HERE/'analysis.md';text=analysis.read_text();text=text.replace('The 29MB owned cost build has exact compressed input readback and awaits this phase’s push before retirement.','After this phase was pushed, exact archive byte readback also allowed retirement of the owned cost build; its derived inputs remain compressed.')
   analysis.write_text(text)
   submit_locked(ROOT,phase,[str(analysis.relative_to(ROOT)),str((HERE/'retirement.csv').relative_to(ROOT))],note='Retired pushed WK cold-selection build: '+str(record['allocated_regular_file_path_bytes'])+' allocated file-path bytes; exact derived archive retained.')
  state['phase']='four-arm KVM evidence pushed; owned build retired; retirement record queued through shared publisher';state_path.write_text(json.dumps(state))
 print(json.dumps(record),flush=True)
