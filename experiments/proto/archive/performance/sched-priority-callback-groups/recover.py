#!/usr/bin/env python3
"""Read selected derived artifacts from PX2's pushed prior measurement."""
from pathlib import Path
import gzip,hashlib,json,tarfile
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
PRIOR=ROOT/'results/proto-sched-priority-loop-cost-20261015-01'
MEMBERS=['step.bc','base.o','step.o','control','field_authority.o','field_authority_load.o','members.h','layout.h','measurement-image-01/arch/x86/boot/bzImage','borrowed-rt/final/fields.tsv','borrowed-rt/entry-component/component-final.bc','borrowed-rt/entry-component/component.o','borrowed-rt/entry-component/fields.tsv','borrowed-rt/kernel-source/tools/lib/bpf/libbpf.a']
def recover(out):
 w=out/'work';w.mkdir(parents=True,exist_ok=True)
 missing=set(MEMBERS)-{n for n in MEMBERS if (w/n).exists()}
 if missing:
  rows=[]
  with tarfile.open(PRIOR/'work-retained.tar.gz','r:gz') as a:
   for m in a:
    n=m.name.removeprefix('work/')
    if n not in missing:continue
    b=a.extractfile(m).read();p=w/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(m.mode)
    rows.append(dict(member=m.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()));missing.remove(n)
    if not missing:break
  assert not missing,missing
  (out/'recovered-derived.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
 return w
if __name__=='__main__':
 import sys
 recover(Path(sys.argv[1]).resolve())
