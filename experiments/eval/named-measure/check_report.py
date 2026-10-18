"""Host controls on copied real receipts; never modify the measured KVM raw."""
from pathlib import Path
import csv,gzip,importlib.util,json,sys,tempfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('generic_measurement',ROOT/'experiments/rt-live/function_measure_report.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
raw=Path(sys.argv[1]).resolve();out=[]
for kind in ['unchanged','failed_job','mixed_clock','changed_duration','entry_mismatch']:
 with tempfile.TemporaryDirectory()as name:
  tmp=Path(name);(tmp/'consumed-inputs.zip').symlink_to(raw/'consumed-inputs.zip')
  for b in sorted((raw/'kvm').iterdir()):
   if not b.is_dir():continue
   dest=tmp/'kvm'/b.name;dest.mkdir(parents=True)
   for relative in ['controller.rc.gz','clock-before.gz','clock-after.gz','measurement-summary.csv.gz','measurement-jobs.csv.gz','command-times.csv.gz','command-replies.jsonl.gz','server/entry-bytes.csv.gz']:
    source=b/relative
    if source.exists():(dest/relative).parent.mkdir(parents=True,exist_ok=True);(dest/relative).write_bytes(source.read_bytes())
  target=tmp/'kvm/priced'/('server/entry-bytes.csv.gz'if kind=='entry_mismatch'else'measurement-jobs.csv.gz')
  if kind!='unchanged':
   rows=m.rows(target)
   if kind=='failed_job':rows[0]['exit_status']='1'
   if kind=='mixed_clock':rows[0]['clock']='CLOCK_MONOTONIC'
   if kind=='changed_duration':rows[0]['elapsed_ns']=str(int(rows[0]['elapsed_ns'])+1)
   if kind=='entry_mismatch':rows[0]['matched']='0'
   import io
   stream=io.StringIO();w=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);target.write_bytes(gzip.compress(stream.getvalue().encode()))
  refused=False
  try:result=m.report(tmp,tmp/'tables')
  except AssertionError:refused=True
  assert refused==(kind!='unchanged'),kind
  out.append(dict(control=kind,refused=refused,expected_refusal=kind!='unchanged',passed=True,new_KVM_calls=0))
m.table(HERE,'reader-controls',out);print('5 copied-receipt controls passed; KVM calls0')
