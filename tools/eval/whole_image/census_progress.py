#!/usr/bin/env python3
"""Read the existing census log; do not start a compiler or verifier guest."""
import argparse
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import zlib

from tools.eval.whole_image.link_census import SourceProgress


def observation(state_path):
    state=json.loads(state_path.read_text())
    progress={}
    for path in sorted(Path(state['raw']).glob('source*.log.gz'),key=lambda p:p.stat().st_mtime_ns):
        decoder=zlib.decompressobj(31);parser=SourceProgress(progress)
        with path.open('rb')as stream:
            while block:=stream.read(65536):
                parser.feed(decoder.decompress(block))
        parser.feed(b'',final=True)
    return dict(observed_at=datetime.now(timezone.utc).isoformat(),
        state=state,source_progress=progress,compiler_calls=0,kvm_calls=0)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',type=Path,default=Path('.build/wk-whole-kernel/link-census-current.json'))
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    result=observation(args.state)
    stamp=datetime.fromisoformat(result['observed_at']).strftime('%Y%m%dT%H%M%S.%fZ')
    receipt=args.out/('observation-'+stamp+'.json.gz')
    result['observation_source']=str(receipt)
    with receipt.open('xb')as stream:stream.write(gzip.compress(json.dumps(result).encode()))
    print(json.dumps(result))


if __name__=='__main__':main()
