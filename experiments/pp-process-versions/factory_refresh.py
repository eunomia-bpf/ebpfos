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
        operations = (a.base_run/'operations_bindings.h.gz').exists()
        constructor = (a.base_run/'constructor.bc.gz').exists()
        projection = (a.base_run/'projection.json.gz').exists()
        discovery = (a.base_run/'owner-source-build.log.gz').exists()
        if operations:
            replaced.update({name+'.gz' for name in ['ops_bindings.cpp', 'ops-bindings', 'operations_bindings.h',
                            'operations_bindings.json', 'ops-compiler-build.log', 'ops-compile.log']})
        if constructor:
            replaced.update({name+'.gz' for name in ['ops_constructor.cpp', 'ops_publication.h', 'debug_linkage.h', 'ops-constructor',
                'factory_projection.c', 'factory_projection.bc', 'factory_projection.d', 'constructor.bc', 'constructor.json',
                'constructor.o', 'constructor-compiler-build.log', 'constructor-projection-build.log',
                'constructor-lower.log', 'constructor-emit.log']})
        if projection:
            replaced.update({name+'.gz' for name in ['owner.btf', 'owner-btf.log', 'ops_projection.cpp', 'ops_owner_path.h',
                            'ops-projection', 'projection.json', 'projection-compiler-build.log']})
        if discovery:
            replaced.update({name+'.gz' for name in ['probe.bc', 'owner-source.d', 'owner-source-build.log']})
        for path in a.base_run.glob('*.gz'):
            if path.name not in replaced:
                shutil.copyfile(path, out/path.name)
        pack('factory_refresh.py', Path(__file__).read_bytes())
        for name in ['probe.c', 'abi.h', 'factory_owner.h']:
            data = (HERE/name).read_bytes()
            (work/'image-build/native'/name).write_bytes(data)
            pack(name, data)
        if constructor:
            name='factory_projection.c'
            data=(HERE/name).read_bytes();(work/'image-build/native'/name).write_bytes(data);pack(name,data)
            pack('ops_constructor.cpp', (HERE.parents[1]/'tools/componentizer/plan/ops_constructor.cpp').read_bytes())
            pack('ops_publication.h', (HERE.parents[1]/'tools/componentizer/plan/ops_publication.h').read_bytes())
            pack('debug_linkage.h', (HERE.parents[1]/'tools/componentizer/debug_linkage.h').read_bytes())
        if projection:
            pack('ops_projection.cpp', (HERE.parents[1]/'tools/componentizer/plan/ops_projection.cpp').read_bytes())
            pack('ops_owner_path.h', (HERE.parents[1]/'tools/componentizer/plan/ops_owner_path.h').read_bytes())
        image = work/'image-build'/out.name
        if operations:
            pack('ops_bindings.cpp', (HERE.parents[1]/'tools/componentizer/plan/ops_bindings.cpp').read_bytes())
        for label in (['ops-compiler-build', 'ops-compile'] if operations else [])+['probe-build']+(['owner-source-build'] if discovery else [])+(
                (['owner-btf', 'projection-compiler-build'] if projection else [])+
                ['constructor-compiler-build', 'constructor-projection-build', 'constructor-lower', 'constructor-emit']
                if constructor else [])+['extra-archive', 'extra-initcalls', 'append-machine', 'native-link']:
            command = json.loads(gzip.decompress((a.base_run/(label+'.log.gz')).read_bytes()).split(b'\n', 1)[0])['argv']
            if label == 'native-link':
                command[command.index('--raw')+1] = str(out/'image')
                command[command.index('--output')+1] = str(image)
            options = {}
            if label == 'owner-btf':
                options = dict(env=dict(os.environ, LD_LIBRARY_PATH=str(work/'image-build/pahole')))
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
            if label == 'ops-compile':
                for name in ['ops-bindings', 'operations_bindings.h', 'operations_bindings.json']:
                    pack(name, (work/'image-build/native'/name).read_bytes())
            if label == 'constructor-projection-build':
                for name in ['ops-constructor', 'factory_projection.bc']+(
                        ['ops-projection', 'projection.json'] if projection else ['factory_projection.d']):
                    pack(name, (work/'image-build/native'/name).read_bytes())
            if label == 'owner-source-build':
                for name in ['probe.bc', 'owner-source.d']:
                    pack(name, (work/'image-build/native'/name).read_bytes())
            if label == 'owner-btf':
                pack('owner.btf', (work/'image-build/native/owner.btf').read_bytes())
            if label == 'constructor-emit':
                for name in ['constructor.bc', 'constructor.json', 'constructor.o']:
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
