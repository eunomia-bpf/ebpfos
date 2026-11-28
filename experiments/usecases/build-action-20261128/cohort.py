"""The one prewritten ten-pair Bazel action comparison, without retries."""
import argparse,gzip,json,statistics,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
from runtime.measure.host_contention import contention_metrics
p=argparse.ArgumentParser(description=__doc__)
for name in ('tree','out','package','userspace','bazel'):p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
def read(out,name):
 f=out/'run'/(name+'.gz');return gzip.decompress(f.read_bytes()).decode()if f.exists()else None
rows=[];pairs=[]
for repetition in range(1,11):
 arms={}
 for condition in (['ebpfos','overlay']if repetition%2 else['overlay','ebpfos']):
  out=a.out/f'repetition-{repetition:02d}-{condition}';out.mkdir(exist_ok=True)
  command=[sys.executable,str(HERE/'run.py'),'--out',str(out),'--condition',condition,'--repetition',str(repetition),'--samples','3','--scales','64,512,2048','--capacity','4096']
  for name in ('tree','package','userspace','bazel'):command+=['--'+name,str(getattr(a,name))]
  with (out/'driver.stdout').open('w')as stdout,(out/'driver.stderr').open('w')as stderr:rc=subprocess.run(command,stdout=stdout,stderr=stderr).returncode
  text=read(out,'observations.jsonl');observations=[json.loads(x)for x in text.splitlines()]if text else[]
  samples=[x for x in observations if x.get('event')=='build-action-rq2-sample'];primary=[x['action_ns']for x in samples if x.get('scale')==2048]
  summary=[x for x in observations if x.get('event')=='build-action-rq2-summary']
  valid=rc==0 and len(samples)==9 and len(primary)==3 and len(summary)==1 and summary[0].get('pass')is True and all(x.get('pass')is not False for x in observations)
  pubtext=read(out,'publication.json');pub=json.loads(pubtext)if pubtext else None
  if condition=='ebpfos':valid=valid and bool(pub)and pub.get('returncode')==0 and pub.get('linked_entries')==2 and pub.get('restored_entries')==2 and pub.get('publication_error')==0 and pub.get('restoration_error')==0
  row=dict(repetition=repetition,condition=condition,driver_returncode=rc,observations=observations,primary_boot_median_ns=statistics.median(primary)if len(primary)==3 else None,required_outcomes_passed=bool(valid),host=contention_metrics(out),publication=None if pub is None else {k:pub.get(k)for k in ('returncode','linked_entries','restored_entries','publication_error','restoration_error','loaded_programs')})
  (out/'result.json').write_text(json.dumps(row,indent=2)+'\n');rows.append(row);arms[condition]=row
  print(json.dumps({k:row[k]for k in ('repetition','condition','driver_returncode','primary_boot_median_ns','required_outcomes_passed')}),flush=True)
 e,o=arms['ebpfos'],arms['overlay'];delta=e['primary_boot_median_ns']-o['primary_boot_median_ns']if e['primary_boot_median_ns']is not None and o['primary_boot_median_ns']is not None else None
 pairs.append(dict(repetition=repetition,difference_ns=delta))
 differences=[x['difference_ns']for x in pairs if x['difference_ns']is not None];complete=len(rows)==20 and len(differences)==10;median=statistics.median(differences)if differences else None
 decision='KEEP'if complete and all(x['required_outcomes_passed']for x in rows)and median<0 else'WITHDRAW'if complete else'INCOMPLETE'
 (a.out/'result.json').write_text(json.dumps(dict(rows=rows,pairs=pairs,median_difference_ns=median,complete=complete,decision=decision),indent=2)+'\n')
