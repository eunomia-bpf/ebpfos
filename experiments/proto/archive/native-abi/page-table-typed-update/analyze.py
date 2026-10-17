#!/usr/bin/env python3
import argparse,csv,gzip,json,statistics,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def audit(out):
 rows=[r for r in csv.DictReader((HERE / 'measurements.csv').open()) if r['run']==out.name]
 assert not any(r['record']=='error' for r in rows)
 cases=[r for r in rows if r['record']=='case'];assert len(cases)==1024
 assert {(int(r['mode']),int(r['flush']),int(r['trial'])) for r in cases}=={(m,f,t) for m in range(2) for f in range(2) for t in range(256)}
 for r in cases:
  n=lambda k:int(r[k]);assert n('errors')==0 and n('warm')==0xaaaaaaaa11111111 and n('restored_pte')==0x160003
  assert n('active_pte')>>12==0x170 and n('value') in (0xaaaaaaaa11111111,0xbbbbbbbb22222222)
  if n('flush'):assert n('stale_read')==n('stale_store')==0
  assert n('stale_read')==(n('value')==0xaaaaaaaa11111111)
  assert n('stale_store')==(n('a')==0xcccccccc33333333)
 assert [r['status'] for r in rows if r['record']=='exit']==['0']
 types=[r for r in rows if r['record']=='type'];assert len(types)==7
 assert all(r['executed']=='0' for r in types)
 with tarfile.open(out/'guest-logs.tar.gz') as t:
  kernel=t.extractfile('kernel.log').read().decode();assert 'WARNING:' not in kernel and 'BUG:' not in kernel
  logs={r['case']:t.extractfile(r['case']+'.log').read().decode() for r in types}
 for f in out.glob('*.gz'):gzip.decompress(f.read_bytes())
 with tarfile.open(out/'executed-sources.tar.gz') as t:
  for name in ('guest.cpp','guest.ld','kvm.cpp','typing.cpp','run.py','analyze.py'):assert t.extractfile(name).read()==(HERE/name).read_bytes()
 result=dict(calls=1024,failures=0,groups=[],verdicts={r['case']:dict(admitted=int(r['admitted']),errno=int(r['errno'])) for r in types},csv_bytes=(HERE / 'measurements.csv').stat().st_size)
 for mode in range(2):
  for flush in range(2):
   cohort=[r for r in cases if int(r['mode'])==mode and int(r['flush'])==flush];ticks=[int(r['ticks']) for r in cohort]
   result['groups'].append(dict(mode=mode,flush=flush,calls=len(cohort),stale_reads=sum(int(r['stale_read']) for r in cohort),stale_stores=sum(int(r['stale_store']) for r in cohort),ticks_min=min(ticks),ticks_median=statistics.median(ticks),ticks_max=max(ticks)))
 assert result['csv_bytes']<=1000000
 (out/'audit.json.gz').write_bytes(gzip.compress((json.dumps(result,indent=2)+'\n').encode()));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);print(json.dumps(audit(p.parse_args().out),indent=2))
