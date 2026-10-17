#!/usr/bin/env python3
import argparse,csv,gzip,json,re,statistics,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def audit(out):
 rows=[r for r in csv.DictReader((HERE / 'measurements.csv').open()) if r['run']==out.name]
 assert not [r for r in rows if r['record']=='error']
 checks=[r for r in rows if r['record']=='check'];assert len(checks)==2
 for r in checks:
  assert all(int(r[k])==0 for k in ('register_errors','last_errors','local_errors','pointer_errors','stack_errors'))
  assert [int(r[k]) for k in ('handovers','driver_resumed','worker_resumed','worker_calls','frame_bytes')]==[1024,512,511,512,56]
  assert 0x180000<=int(r['worker_sp'])<0x188000 and 0x1e0000<=int(r['driver_sp'])<0x1f0000
 timing=[r for r in rows if r['record']=='time'];assert len(timing)==22
 samples={}
 for r in timing:
  key=(int(r['round']),int(r['mode']));assert key not in samples;samples[key]=int(r['ticks'])/int(r['handovers'])
 assert set(samples)=={(r,m) for r in range(11) for m in range(2)}
 types=[r for r in rows if r['record']=='type'];assert len(types)==4
 assert {r['case']:int(r['admitted']) for r in types}==dict(local_frame=1,assign_frame_pointer=0,saved_sp_scalar=1,saved_sp_dereference=0)
 assert [r['status'] for r in rows if r['record']=='exit']==['0']
 with tarfile.open(out/'guest-logs.tar.gz') as t:
  logs={name:t.extractfile(name).read().decode() for name in ('assign_frame_pointer.log','saved_sp_dereference.log','kernel.log')}
 assert 'frame pointer is read only' in logs['assign_frame_pointer.log']
 assert "invalid mem access 'scalar'" in logs['saved_sp_dereference.log']
 assert 'WARNING:' not in logs['kernel.log'] and 'BUG:' not in logs['kernel.log']
 for f in out.glob('*.gz'):gzip.decompress(f.read_bytes())
 with tarfile.open(out/'executed-sources.tar.gz') as t:
  for name in ('guest.cpp','guest.ld','kvm.cpp','typing.cpp','run.py','analyze.py'):assert t.extractfile(name).read()==(HERE/name).read_bytes()
 dis=gzip.open(out/'guest-disassembly.log.gz','rt').read();ir=gzip.open(out/'guest.ll.gz','rt').read()
 assert 'prepare_transfer' in dis and 'store ptr %2, ptr %0' in ir
 result=dict(checked_handovers=2048,timed_handovers=880000,failures=0,stock_admitted=2,stock_rejected=2,
  ticks_per_handover={str(m):dict(min=min(samples[r,m] for r in range(11)),median=statistics.median(samples[r,m] for r in range(11)),max=max(samples[r,m] for r in range(11))) for m in range(2)},
  paired_extra_ticks=dict(min=min(samples[r,1]-samples[r,0] for r in range(11)),median=statistics.median(samples[r,1]-samples[r,0] for r in range(11)),max=max(samples[r,1]-samples[r,0] for r in range(11))),
  csv_rows=len(list(csv.DictReader((HERE / 'measurements.csv').open()))),csv_bytes=(HERE / 'measurements.csv').stat().st_size)
 assert result['csv_bytes']<=1000000
 (out/'audit.json.gz').write_bytes(gzip.compress((json.dumps(result,indent=2)+'\n').encode()))
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);print(json.dumps(audit(p.parse_args().out),indent=2))
