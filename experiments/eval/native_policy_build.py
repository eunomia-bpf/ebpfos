#!/usr/bin/env python3
"""Link a native-policy oracle pair from retained Linux object files.

The differing input is mm/vma.o, supplied by the two complete C frontend
outputs already used by the verified experiment. The recipe also rebuilds
its common registration objects in both images. Linux's ordinary native
LTO/link, objtool, BTF and boot-image steps use the frozen image recipe.
This does not run the whole-image eBPF compiler or verifier worklist.
"""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['base', 'source', 'source-run', 'recipe', 'pahole', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--original-aggregate', type=Path, help='resume the completed native aggregate after an image-construction failure')
    args = parser.parse_args()
    base, source, source_run, recipe, pahole, work, out = [getattr(args, n.replace('-', '_')).resolve() for n in ['base', 'source', 'source-run', 'recipe', 'pahole', 'work', 'out']]
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, LD_LIBRARY_PATH=str(pahole.parent))
    records = []
    for version in ['original', 'revised']:
        folder = work/version; folder.mkdir(exist_ok=True)
        frontend = source_run/'checked'/version
        (folder/'vma.o').write_bytes(gzip.decompress((frontend/'vma.bc.gz').read_bytes()))
        shutil.copyfile(frontend/'vma.c', folder/'vma.c')
        command = ['python3', str(recipe), '--base', str(base), '--source', str(source),
                   '--native-set', str(source/'include/linux/ebpfos_native_set.def'),
                   '--pahole', str(pahole),
                   '--output', str(folder/'image'), '--raw', str(out/version)]
        command += ['--machine-object', str(args.original_aggregate.resolve())] if version == 'original' and args.original_aggregate else ['--replacement', 'mm/vma.o='+str(folder/'vma.o')]
        record = dict(version=version, argv=command, frontend=str(frontend/'vma.bc.gz'))
        records.append(record)
        (out/'build-commands.json.gz').write_bytes(gzip.compress(json.dumps(records, indent=2).encode()))
        with (out/(version+'-build.log')).open('w') as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, env=env)
        record['rc'] = result.returncode
        (out/'build-commands.json.gz').write_bytes(gzip.compress(json.dumps(records, indent=2).encode()))
        print(version, 'native link', result.returncode, flush=True)
        result.check_returncode()
        saved = out/'images'/version; saved.mkdir(parents=True)
        for name, path in [('bzImage', folder/'image/arch/x86/boot/bzImage'), ('vmlinux', folder/'image/vmlinux')]:
            (saved/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes(), compresslevel=1))
        shutil.copyfile(folder/'vma.c', saved/'vma.c')
    (out/'native_policy_build.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))


if __name__ == '__main__': main()
