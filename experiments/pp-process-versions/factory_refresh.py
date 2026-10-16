#!/usr/bin/env python3
"""Recompile the diagnostic owner in its existing frozen native build."""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import traceback

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'base-run']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, data):
        (out/(name+'.gz')).write_bytes(gzip.compress(data))

    try:
        # Reuse the frozen service/type inputs. The first image and commands
        # remain in base-run; only our native diagnostic owner is recompiled.
        replaced = {'bzImage.gz', 'vmlinux.gz', 'probe.o.gz', 'probe.d.gz', 'probe.c.gz', 'abi.h.gz',
                    'probe-build.log.gz', 'extra.lds.gz', 'extra-archive.log.gz', 'extra-initcalls.log.gz',
                    'append-machine.log.gz', 'native-link.log.gz', 'failure.log.gz'}
        for path in a.base_run.glob('*.gz'):
            if path.name not in replaced:
                shutil.copyfile(path, out/path.name)
        pack('factory_refresh.py', Path(__file__).read_bytes())
        for name in ['probe.c', 'abi.h']:
            data = (HERE/name).read_bytes()
            (work/'image-build/native'/name).write_bytes(data)
            pack(name, data)
        image = work/'image-build'/out.name
        for label in ['probe-build', 'extra-archive', 'extra-initcalls', 'append-machine', 'native-link']:
            command = json.loads(gzip.decompress((a.base_run/(label+'.log.gz')).read_bytes()).split(b'\n', 1)[0])['argv']
            if label == 'native-link':
                command[command.index('--raw')+1] = str(out/'image')
                command[command.index('--output')+1] = str(image)
            options = {}
            if label == 'extra-initcalls':
                options = dict(cwd=work/'image-build', env=dict(os.environ, NM='llvm-nm-18',
                               objtree=str(work/'image-build'), PARALLELISM='1'))
            r = subprocess.run(command, capture_output=True, **options)
            pack(label+'.log', json.dumps(dict(argv=command, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
            print(label, r.returncode, flush=True)
            r.check_returncode()
            if label == 'probe-build':
                for name in ['probe.o', 'probe.d']:
                    pack(name, (work/'image-build/native'/name).read_bytes())
            if label == 'extra-initcalls':
                order = re.sub(r'(\.initcall[0-9a-z]+\.init\s*:\s*\{)',
                               lambda m: m[0]+'\n *('+m[0].split(':')[0].strip()+');', r.stdout.decode())
                (work/'image-build/extra.lds').write_text(order)
                pack('extra.lds', order.encode())
        for name, path in [('bzImage', image/'arch/x86/boot/bzImage'), ('vmlinux', image/'vmlinux')]:
            pack(name, path.read_bytes())
        pack('refresh-inputs.json', json.dumps(vars(a), default=str, indent=2).encode())
    except BaseException:
        pack('refresh-failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
