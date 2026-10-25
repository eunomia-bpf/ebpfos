#!/usr/bin/env python3
"""Import complete real KVM records while their measured objects still exist."""
import argparse
import gzip
import json
from pathlib import Path
import tarfile
import time

from cache import Cache, verdict_key
import run


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    source=args.run.resolve();out=args.out.resolve()
    with gzip.open(source/'identity.json.gz','rt') as f:identity=json.load(f)
    cache=Cache(run.ROOT/'results/wk-cache',out)
    protocol=identity['measurement_protocol']
    context=(identity['input']['image.bzImage'],identity['input']['vmlinux.btf'],
             identity['compiler']['loader'],protocol)
    objects={};processed=set();loaded=set()
    while True:
        for path in (source/'load-objects').glob('*.o.gz'):
            index=int(path.name.removesuffix('.o.gz'))
            if index in objects:continue
            try:obj=gzip.decompress(path.read_bytes())
            except (OSError,EOFError):continue
            objects[index]=verdict_key(obj,*context)
        for path in sorted((source/'kvm').glob('*.tar.gz')):
            if path.name in processed:continue
            try:
                # Require the complete gzip checksum before importing any
                # record; the producer can still be writing this archive.
                with gzip.open(path,'rb') as f:
                    while f.read(1<<20):pass
                records={}
                with tarfile.open(path) as archive:
                    for member in archive:
                        name=member.name.removeprefix('./')
                        if not member.isfile() or '.' not in name:continue
                        number,kind=name.rsplit('.',1)
                        if number.isdigit() and kind in {'json','verifier','libbpf'}:
                            records.setdefault(int(number),{})[kind]=archive.extractfile(member).read()
            except (OSError,EOFError,tarfile.TarError):continue
            for index,record in records.items():
                if set(record)!={'json','verifier','libbpf'}:continue
                if index not in objects:
                    raise RuntimeError(f'{source}: measured load object unavailable for {index}')
                cache.save_verdict(objects[index],record,dict(run=str(source),archive=path.name,load_id=index))
                loaded.add(index)
            processed.add(path.name)
            print(f'imported {len(processed)} archives; {len(loaded)} complete loads',flush=True)
        cache.snapshot()
        run.packed(out/'import.json.gz',json.dumps(dict(source=str(source),object_keys=len(objects),
            complete_loads=len(loaded),archives=sorted(processed))).encode())
        if (source/'whole-run-audit.json.gz').exists():break
        time.sleep(10)
    cache.close(True)


if __name__=='__main__':main()
