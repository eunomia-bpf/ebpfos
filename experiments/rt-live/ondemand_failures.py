#!/usr/bin/env python3
"""Retain actual named JIT execution failures; refuse the same artifact again.

This is runtime differential feedback, not an admission verdict. A changed
object can be checked again normally. Unattributed guest failures stay errors.
"""
import argparse,gzip,hashlib,json,re
from pathlib import Path


def failures(run, offered):
 data=offered.read_bytes();rows=json.loads(gzip.decompress(data)if offered.suffix=='.gz'else data);by_name={r['function']:r for r in rows if r['status']=='emitted'};found=[]
 for path in sorted(run.glob('*-serial.log.gz')):
  text=gzip.decompress(path.read_bytes()).decode(errors='replace')
  if 'Oops:'not in text and 'Kernel panic'not in text:continue
  # RIP is the faulting instruction. Other backtrace frames are not blamed.
  names=set(re.findall(r'RIP:.*?bpf_prog_[0-9a-f]+_(\S+?)\+0x',text))
  for name in sorted(names):
   if name not in by_name:continue
   row=by_name[name];object=Path(row['object']);found.append(dict(function=name,object=str(object),object_sha256=hashlib.sha256(object.read_bytes()).hexdigest(),reason='actual JIT execution fault',fault_function=name,serial=str(path),source_admission_revoked=False,linked_credit=0))
 if any(('Oops:'in gzip.decompress(p.read_bytes()).decode(errors='replace')or 'Kernel panic'in gzip.decompress(p.read_bytes()).decode(errors='replace'))for p in run.glob('*-serial.log.gz')) and not found:raise RuntimeError('guest fault has no attributable offered root; keep batch failed')
 return found


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--offered',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows=failures(a.run,a.offered);a.out.write_bytes(gzip.compress(json.dumps(rows).encode(),mtime=0));print(json.dumps(dict(failed_versions=len(rows),functions=[r['function']for r in rows])),flush=True)
if __name__=='__main__':main()
