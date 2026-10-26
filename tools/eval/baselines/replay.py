#!/usr/bin/env python3
"""Replay an exact saved baseline once in a fresh KVM guest."""
import argparse
import gzip
import hashlib
import importlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.kvm_guest import guest
from tools.eval.whole_image.scratch_space import allocated,CAP_BYTES,RESERVE_BYTES


def packed(path,value):
    path.write_bytes(gzip.compress(json.dumps(value).encode()))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args();config=json.loads(args.config.read_text())
    work=args.work.resolve();raw=args.out.resolve();source=Path(config['source']).resolve()
    work.mkdir(parents=True,exist_ok=True);raw.mkdir(parents=True,exist_ok=True)
    # A repeated invocation must not overwrite an execution's evidence.
    with(raw/'launch.claim').open('xb'):pass
    if allocated()>=CAP_BYTES-RESERVE_BYTES:raise RuntimeError('WK scratch reserve reached')
    label=config['label'];original=json.loads(gzip.decompress((source/(label+'-command.json.gz')).read_bytes()))
    if config.get('image_archive'):
        image=work/'bzImage';image.write_bytes(gzip.decompress(Path(config['image_archive']).read_bytes()))
    else:image=Path(original['argv'][original['argv'].index('-kernel')+1])
    actual=hashlib.sha256(image.read_bytes()).hexdigest()
    if actual!=original['image_sha256']:raise ValueError('baseline image differs from the saved copy')
    artifacts=work/'artifacts';artifacts.mkdir(exist_ok=True)
    files={}
    for name,archive in config['files'].items():
        target=artifacts/name;target.write_bytes(gzip.decompress((source/archive).read_bytes()));target.chmod(0o755);files[name]=target
    launch=gzip.decompress((source/'launch.sh.gz').read_bytes()).decode()
    (raw/'launch.sh.gz').write_bytes((source/'launch.sh.gz').read_bytes())
    packed(raw/'inputs.json.gz',dict(config=config,source=str(source),image_sha256=actual,
        protocol='one predeclared exact-input fresh-guest replay; no timing-based repetitions',compiler_calls=0))
    status=1
    guest_status=None
    try:
        guest(work,raw,image,files,launch,label,memory_mib=4096,timeout_seconds=300,retire_staging=True)
        guest_status=int(gzip.decompress((raw/label/'launch.rc.gz').read_bytes()))
        if guest_status:raise RuntimeError('baseline workload failed; exact raw retained')
        module=importlib.import_module('tools.eval.baselines.'+config['reporter'])
        module.report(SimpleNamespace(out=raw,report=args.report,**config.get('report_args',{})))
        status=0
    finally:packed(raw/'exit.json.gz',dict(returncode=status,guest_returncode=guest_status))
    return 0


if __name__=='__main__':raise SystemExit(main())
