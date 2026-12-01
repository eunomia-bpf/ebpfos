"""Prepare the HAProxy roots, the parser EOF repair and the lease-swap repair (ebpfos_ptview_mm_retain and its only caller ebpfos_rule_bind_view, which the image inlines it into) with the shared producer."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    common = [sys.executable, str(ROOT/'tools/eval/composition/source.py'),
              '--tree', str(args.tree), '--definitions', str(HERE),
              '--preamble', str(HERE/'preamble.h')]
    plain = [sys.executable, str(ROOT/'tools/eval/composition/source.py'),
             '--tree', str(args.tree), '--definitions', str(HERE)]
    commands = [common + ['--out', str(args.out), '--function', 'tcp_recvmsg',
        '--also-function', 'tcp_sendmsg', '--also-function', 'tcp_close',
        '--source', 'net/ipv4/tcp.c', '--recipe', 'net/ipv4/.tcp.o.cmd',
        '--import-callee', 'tcp_recvmsg_locked'],
        common + ['--out', str(args.out/'parser'), '--function', 'tcp_bpf_recvmsg_parser',
        '--source', 'net/ipv4/tcp_bpf.c', '--recipe', 'net/ipv4/.tcp_bpf.o.cmd'],
        plain + ['--out', str(args.out/'ptview'), '--function', 'ebpfos_ptview_mm_retain',
        '--source', 'kernel/ebpfos/ptview.c', '--recipe', 'kernel/ebpfos/.ptview.o.cmd'],
        plain + ['--out', str(args.out/'bindview'), '--function', 'ebpfos_rule_bind_view',
        '--source', 'kernel/ebpfos/kernel_rule.c', '--recipe', 'kernel/ebpfos/.kernel_rule.o.cmd']]
    if args.dry_run:
        for command in commands:
            subprocess.run(command + ['--dry-run'], cwd=ROOT, check=True)
        return
    args.out.mkdir(parents=True, exist_ok=True)
    def compile_unit(item):
        index, command = item
        with (args.out/f'unit-{index}.log').open('w') as log:
            log.write(json.dumps(command)+'\n');log.flush()
            subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(compile_unit, enumerate(commands)))
    entries = []
    for folder in (args.out, args.out/'parser', args.out/'ptview', args.out/'bindview'):
        entries.extend(json.loads((folder/'bound/entries.json').read_text()))
    from runtime.link.image import link_objects, prepare
    from tools.toolchain import path
    entries = link_objects(entries, args.out/'elf-link', linker=path('elf-link'), jobs=2)
    prepare(entries, args.out/'package', pack_objects=True,
            native_image=args.tree/'inputs/native.vmlinux')
    (args.out/'package/entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    print(json.dumps(dict(entries=len(entries), package=str(args.out/'package'),
                          image_build=False)))


if __name__ == '__main__':
    main()
