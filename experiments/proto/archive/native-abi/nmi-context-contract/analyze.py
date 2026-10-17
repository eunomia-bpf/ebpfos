#!/usr/bin/env python3
import argparse,csv,gzip,json,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def audit(out):
 rows=[r for r in csv.DictReader((HERE / 'measurements.csv').open()) if r['run']==out.name]
 assert not [r for r in rows if r['record']=='error']
 cases=[r for r in rows if r['record']=='case'];assert len(cases)==8
 assert {(int(r['mode']),int(r['cpu'])) for r in cases}=={(m,c) for m in range(2) for c in range(4)}
 for r in cases:
  n=lambda k:int(r[k]);assert n('fires')==n('delivered')==n('calls')==64
  assert all(n(k)==0 for k in ('timeouts','not_nmi','irq_enabled','missing_regs','changed_state','local_errors','pid_errors','cpu_errors','other_cpu_changes','errors'))
  assert n('last_pid')==n('pid') and n('last_cpu')==n('cpu') and n('last_ns')>0
 assert [r['status'] for r in rows if r['record']=='exit']==['0']
 negatives=[r for r in rows if r['record']=='type'];assert len(negatives)==2 and all(r['executed']=='0' for r in negatives)
 entry=next(r for r in negatives if r['case']=='sleepable_raw_entry');assert entry['admitted']=='1' and entry['attach_attempted']=='1' and entry['attached']=='0' and int(entry['attach_errno'])!=0
 copy_control=next(r for r in negatives if r['case']=='sleepable_user_copy');assert copy_control['admitted']=='0' and int(copy_control['errno'])!=0
 done=next(r for r in rows if r['record']=='done');assert all(int(done[k])==0 for k in ('failures','recursion_misses'))
 assert int(done['native_calls'])==int(done['compiled_calls'])==256 and int(done['delivered'])==512
 with tarfile.open(out/'guest-logs.tar.gz') as t:
  kernel=t.extractfile('kernel.log').read().decode();assert 'WARNING:' not in kernel and 'BUG:' not in kernel
  verifier=t.extractfile('verifier.log').read().decode();assert 'trusted_ptr_task_struct' in verifier
  copy=t.extractfile('sleepable_user_copy.log').read().decode();assert 'sleepable' in copy
 for f in out.glob('*.gz'):gzip.decompress(f.read_bytes())
 with tarfile.open(out/'executed-sources.tar.gz') as t:
  for name in ('Makefile','probe.c','abi.h','px3_trace.h','component.c','control.cpp','run.py','analyze.py'):assert t.extractfile(name).read()==(HERE/name).read_bytes()
 result=dict(delivered=512,native=256,compiled=256,failures=0,negative_verdicts=[{k:v for k,v in r.items() if v} for r in negatives],program={k:v for k,v in next(r for r in rows if r['record']=='program').items() if v},csv_rows=len(rows),csv_bytes=(HERE / 'measurements.csv').stat().st_size)
 assert result['csv_bytes']<=1000000
 (out/'audit.json.gz').write_bytes(gzip.compress((json.dumps(result,indent=2)+'\n').encode()));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);print(json.dumps(audit(p.parse_args().out),indent=2))
