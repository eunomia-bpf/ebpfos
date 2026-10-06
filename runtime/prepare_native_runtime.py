#!/usr/bin/env python3
"""Bind a source recipe to its instrumented runtime using C++/libbpf tools."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from resource_lock import shared_lock
from unified_cohort import prepare_koperation_data

ROOT = Path(__file__).resolve().parents[1]


def snapshot_native(native, metadata):
    """Retain the image and metadata before its shared Kbuild directory is reused."""
    retained = metadata / 'native-image'
    with shared_lock('kernel-build'):
        for name in ('arch/x86/boot/bzImage', 'vmlinux', 'System.map'):
            source = native / name
            if name == 'arch/x86/boot/bzImage' and not source.is_file():
                source = native / 'image.bzImage'
            target = retained / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    return retained


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--native-build', type=Path, required=True)
    parser.add_argument('--btf-tool', type=Path, required=True)
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text())
    native, metadata = args.native_build.resolve(), args.metadata.resolve()
    metadata.mkdir(parents=True, exist_ok=True)
    native = snapshot_native(native, metadata)
    cfg = prepare_koperation_data(cfg, metadata)
    image, btf = native / 'arch/x86/boot/bzImage', native / 'vmlinux'
    addresses = metadata / 'native-addresses.tsv'
    functions = metadata / 'native-btf-functions.txt'
    kop_ids = metadata / 'koperation-ids.tsv'
    compiler = Path(cfg['entry_plugin']).parent
    commands = [
        [compiler / 'native-symbols', native / 'System.map', addresses],
        [args.btf_tool.resolve(), '--btf-functions', btf, functions],
        [ROOT / 'tools/componentizer/plan/koperation_image_ids.sh', image,
         Path(cfg['koperation_data']) / 'btf-bindings.tsv'],
    ]
    for index, command in enumerate(commands):
        with (metadata / f'tool-{index}.log').open('w') as log:
            if index == 2:
                with kop_ids.open('w') as output:
                    subprocess.run(command, stdout=output, stderr=log, check=True)
            else:
                subprocess.run(command, stdout=log, stderr=log, check=True)
    # Source ABI and source role stay at the canonical pin. Numeric runtime
    # type IDs, addresses and operation descriptors must name the live image.
    cfg.update(runtime_btf=str(btf), native_addresses=str(addresses),
               native_btf_functions=str(functions), kop_ids=str(kop_ids))
    cfg['env'].update(EBPFOS_TYPE_BTF=str(btf), EBPFOS_ROUTE_RUNTIME_BTF=str(btf),
                      EBPFOS_NATIVE_ADDRESSES=str(addresses))
    if cfg.get('load_command'):
        index = cfg['load_command'].index('--image') + 1
        cfg['load_command'][index] = str(image)
    args.output.write_text(json.dumps(cfg, indent=2) + '\n')


if __name__ == '__main__':
    main()
