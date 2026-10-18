#!/usr/bin/env python3
"""Restore only real derived files; this makes no new verifier claim."""
from pathlib import Path
import argparse,csv,hashlib,zipfile
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(a.archive)as z:
 for r in csv.DictReader(Path(__file__).with_name('retained-artifacts.csv').open()):
  data=z.read(r['member']);assert hashlib.sha256(data).hexdigest()==r['sha256'];(a.out/Path(r['member']).name).write_bytes(data)
