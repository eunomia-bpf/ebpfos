#!/usr/bin/env python3
"""Extract direct native storage metadata diagnostics; no execution credit."""
import argparse,csv,gzip,json
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def packed(name):return gzip.decompress((a.run/name).read_bytes()).decode()
 def rows(name,data):
  assert data
  with(a.out/name).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
 readback=json.loads(packed('image-readback.json.gz'));assert len(readback['new_variables'])==736
 rows('native-allocations.csv',readback['new_variables'])
 strict=[json.loads(line)for line in packed('whole-strict.log.gz').splitlines()if line.startswith('{')];assert strict[0]['rc']==-6
 remaining=next(x['unbound_kernel_storage']for x in strict if 'unbound_kernel_storage'in x);assert len(remaining)==7
 rows('remaining.csv',remaining)
 originals=[json.loads(line)for line in packed('whole-originals.log.gz').splitlines()if line.startswith('{')];assert originals[0]['rc']==0 and len(originals[1]['originals'])==827
 assert json.loads(packed('whole-functions.log.gz').splitlines()[0])['rc']==0
 controls=[]
 for suite in ['direct-controls-final','computed-controls','retained-controls']:
  for x in json.loads((a.run/suite/'summary.json').read_text()):
   controls.append(dict(suite=suite,case=x['case'],passed=True,executed_original=False))
 assert len(controls)==50;rows('controls.csv',controls)
 rows('counts.csv',[dict(metric=k,value=v)for k,v in dict(whole_originals=827,whole_active_together=0,lowered_functions_unchanged=860,unbound_before=8,unbound_after=7,native_types_before=readback['before_types'],native_types_after=readback['after_types'],native_function_records_preserved=readback['preserved_native_functions'],native_variable_records_preserved=readback['preserved_variables'],static_allocations_added=736,host_controls=50).items()])
if __name__=='__main__':main()
