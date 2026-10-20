#!/usr/bin/env python3
"""Inventory fixture eligibility without making admission or price claims."""
import argparse,csv,gzip,subprocess
from pathlib import Path
def scan(raw,protocol):
 code=raw/protocol;w=code/'work';out=w/'table-frontier';out.mkdir();selected=w/'selected'
 with(selected/'functions-0.tsv').open()as f:rows=list(csv.DictReader(f,delimiter='\t'))
 inputs=w/'table-frontier.tsv';inputs.write_text(''.join(r['id']+'\t'+r['function']+'\n'for r in rows))
 p=subprocess.run([str(w/'filter'),str(inputs),str(selected),str(out),'--owned-tables'],capture_output=True);(raw/'frontier-filter.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr));p.check_returncode()
 for name in ['eligibility.csv','owned-inputs.csv']:(raw/('frontier-'+name+'.gz')).write_bytes(gzip.compress((out/name).read_bytes()))
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('protocol');a=p.parse_args();scan(a.raw.resolve(),a.protocol)
