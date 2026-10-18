#!/usr/bin/env python3
"""Restore the two actual unchanged compiled body/authority triples."""
from pathlib import Path
import argparse,csv,hashlib,json,zipfile
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);files=[]
with zipfile.ZipFile(a.archive)as z:
 for r in csv.DictReader(Path(__file__).with_name('retained-artifacts.csv').open()):
  data=z.read(r['member']);assert hashlib.sha256(data).hexdigest()==r['sha256'];target=a.out/Path(r['member']).name;target.write_bytes(data);files.append(str(target))
print(json.dumps(dict(functions=2,files=files,new_compiler_or_KVM_calls=0)))
