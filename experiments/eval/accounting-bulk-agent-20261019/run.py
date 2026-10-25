"""Execute through the shared measurement plan, including counted preflight."""
from pathlib import Path
import gzip,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-bulk-current.json';state=json.loads(state_path.read_text());work,raw=Path(state['build']),Path(state['raw'])
 session=json.loads((HERE/'session.json').read_text())
 labels=sys.argv[1:]or ['counted','native-before','priced','native-after','priced-2','priced-3']
 for label in labels:
  if(raw/'kvm'/label).exists():raise ValueError('retain first actual attempt;do not overwrite '+label)
  run_plan(session,ROOT,work/'runs',raw,label)
  for j in rows(raw/'kvm'/label/'measurement-jobs.csv.gz'):
   if j['workload']!='busybox-id':continue
   for suffix in ['.log.gz','-peer.log.gz']:
    values=list(map(int,gzip.decompress((raw/'kvm'/label/('job-'+j['job']+suffix)).read_bytes()).decode().split()))
    assert values==list(range(4097)),(label,j['job'],suffix)
  state['phase']=label+' actual KVM/BusyBox outputs passed';state_path.write_text(json.dumps(state));print(state['phase'],flush=True)

if __name__=='__main__':main()
