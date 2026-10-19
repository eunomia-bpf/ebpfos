"""Freeze/replay the six-arm study, integrate real results and publish cleanup."""
from pathlib import Path
import gzip,json,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(HERE))
from runtime.measurement import table,table_rows
from replay import check
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json';s=json.loads(state_path.read_text());raw=Path(s['raw']);work=Path(s['build'])
 assert len(table_rows(HERE/'measurement-readback','measurement-runs'))==6
 with zipfile.ZipFile(raw/'readers.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  z.writestr('repository/runtime/__init__.py','')
  for relative in ['runtime/measurement.py','runtime/kernel_switch.py','experiments/eval/sqlite-cli-agent-20261019/report.py']:
   z.write(ROOT/relative,'repository/'+relative)
 result,checked=check(raw,HERE/'measurement-readback');assert result['boots']==6;table(HERE,'packed-replay',checked)
 with zipfile.ZipFile(raw/'derived-build.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
  for p in sorted(work.rglob('*')):
   if p.is_file()and not p.is_symlink()and not any(n in p.relative_to(work).parts for n in ['transport','report-view','__pycache__']):
    assert p.name not in ['vmlinux','bzImage'],'canonical images/BTF are borrowed,never archived';z.write(p,str(p.relative_to(work)))
  for p in HERE.glob('*.py'):z.write(p,'source/'+str(p.relative_to(ROOT)))
  z.write(HERE/'mmap_cost.c','source/'+str((HERE/'mmap_cost.c').relative_to(ROOT)))
 p=HERE/'analysis.md';text=p.read_text();text+='\nAll'+str(len(checked))+' primary tables reproduce byte forbyte fromthe original packed KVM exports andfrozen readers with0 new compiler/KVM calls. [Packed replay](packed-replay.csv). Derived per-function objects/source andgenerated application inputs are compressed;canonical IR/BTF/images are not archived. Retirement waits for exact analysis/CSV push.\n';p.write_text(text)
 with locked(ROOT)as phase:
  paths=[str(p.relative_to(ROOT))for p in HERE.rglob('*')if p.is_file()and '__pycache__'not in p.parts]
  submit_locked(ROOT,phase,paths,note=f"WK completes six packaged SQLite global KVM arms:{result['jobs']} exact-output jobs;{len(checked)} primary tables replay byte-identically frompacked exports. Both task-route refusals retained/charged;no per-process,source-closure ornew-name claim. Application/ordinary/API costs separate;finished build cleanup follows exact data push.")
 s.update(phase='six primary KVM checked;packed replay verified;integration pending',primary_tables=len(checked));state_path.write_text(json.dumps(s))
 import subprocess
 subprocess.run([sys.executable,str(HERE/'integrate.py')],check=True)
 subprocess.run([sys.executable,str(HERE/'retire.py')],check=True)

if __name__=='__main__':main()
