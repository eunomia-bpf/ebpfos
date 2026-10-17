#!/usr/bin/env python3
"""Recover only derived component files; read the retired native image in memory."""
from pathlib import Path
import gzip,hashlib,json,os,tarfile
ROOT=next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file());ARCHIVE=ROOT/'results/rt-scheduler-switch-20261015-05/retained-step.tar.gz';RECEIPT=ROOT/'results/rt-scheduler-switch-20261015-05/retained-artifacts.json.gz';HANDOFF=ROOT/'.build/p-entry-callbacks-20261015/image-controlled';OPEN=[]
FILES=['selection.json.gz','final/component.o','final/component-contracts.bc','final/component-final.bc','final/fields.tsv','kernel-source/tools/lib/bpf/libbpf.a','entry-component/component.o','entry-component/component-final.bc','entry-component/fields.tsv']
def recover(out):
 cache=out/'work/borrowed-rt';cache.mkdir(parents=True,exist_ok=True);expected=json.loads(gzip.decompress(RECEIPT.read_bytes()))['files'];missing={n for n in FILES if not (cache/n).exists()};native=None;rows=[]
 with tarfile.open(ARCHIVE,'r:gz') as archive:
  for m in archive:
   if m.name not in missing and m.name!='native-build/image/vmlinux':continue
   b=archive.extractfile(m).read();wanted=expected[m.name];assert len(b)==wanted['size'] and hashlib.sha256(b).hexdigest()==wanted['sha256'],m.name
   if m.name=='native-build/image/vmlinux':
    fd=os.memfd_create('px2-retained-native-image');os.write(fd,b);OPEN.append(fd);native=Path('/proc')/str(os.getpid())/'fd'/str(fd)
   else:
    path=cache/m.name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b);missing.remove(m.name);rows.append(dict(member=m.name,bytes=len(b),sha256=wanted['sha256']))
   if native is not None and not missing:break
 assert native is not None and not missing
 if rows:(out/('recovered-derived-%02d.json.gz'%len(list(out.glob('recovered-derived-*.json.gz'))))).write_bytes(gzip.compress(json.dumps(dict(archive=str(ARCHIVE),members=rows,native_image='anonymous memory descriptor, not copied to disk')).encode()))
 return cache,native
