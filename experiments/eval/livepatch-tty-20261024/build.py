#!/usr/bin/env python3
"""Build a livepatch comparison image without copying canonical IR/BTF/images."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT=Path(__file__).resolve().parents[3]

def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=8);a=p.parse_args();w=a.work.resolve();r=a.out.resolve()
    r.mkdir(parents=True,exist_ok=True)
    claim=os.open(r/'build.claim',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(claim)
    started=time.monotonic_ns();rc=1
    def run(label,argv,cwd=ROOT):
        argv=list(map(str,argv));packed(r/(label+'-command.json.gz'),dict(argv=argv,cwd=str(cwd)))
        with gzip.open(r/(label+'.log.gz'),'wb')as log:
            q=subprocess.Popen(argv,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            for block in iter(lambda:q.stdout.read(65536),b''):log.write(block)
            status=q.wait()
        packed(r/(label+'-exit.json.gz'),dict(returncode=status));
        if status:raise subprocess.CalledProcessError(status,argv)
    try:
        w.mkdir(parents=True,exist_ok=True);source=w/'source';source.mkdir();image=w/'image';image.mkdir()
        revision=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'rev-parse','HEAD']).decode().strip()
        packed(r/'protocol.json.gz',dict(kernel_commit=revision,canonical_config='/workspaces/canonical/20261006-2d3e88d9f/kernel.config',
            purpose='livepatch comparison; not a canonical whole-image refresh',
            changes=['MODULES=y','MODULE_UNLOAD=y','LIVEPATCH=y','UNWINDER_ORC=y instead of UNWINDER_GUESS'],
            original_image_btf_ir_copies=0,jobs=a.jobs))
        # A source-only archive is an immutable build input, not a Git checkout.
        archive=subprocess.Popen(['git','-C',str(ROOT/'kernel'),'archive',revision],stdout=subprocess.PIPE)
        extracted=subprocess.run(['tar','-xf','-','-C',str(source)],stdin=archive.stdout,capture_output=True)
        archive.stdout.close();ar=archive.wait();packed(r/'source-extract.json.gz',dict(archive_rc=ar,tar_rc=extracted.returncode,stderr=extracted.stderr.decode()))
        if ar or extracted.returncode:raise RuntimeError('source extraction failed')
        config=Path('/workspaces/canonical/20261006-2d3e88d9f/kernel.config').read_bytes()
        (image/'.config').write_bytes(config);(r/'before.config.gz').write_bytes(gzip.compress(config))
        run('configure',[source/'scripts/config','--file',image/'.config','--enable','MODULES','--enable','MODULE_UNLOAD','--enable','LIVEPATCH','--disable','UNWINDER_GUESS','--enable','UNWINDER_ORC'])
        make=['make','-C',source,'O='+str(image),'LLVM=-18','LLVM_IAS=1']
        run('olddefconfig',make+['olddefconfig'])
        (r/'after.config.gz').write_bytes(gzip.compress((image/'.config').read_bytes()))
        run('image-build',make+['-j'+str(a.jobs),'bzImage','modules'])
        rc=0
    finally:
        packed(r/'build-exit.json.gz',dict(returncode=rc,elapsed_ns=time.monotonic_ns()-started))
        (r/'build.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
    return rc
if __name__=='__main__':raise SystemExit(main())
