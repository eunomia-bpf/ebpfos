"""Configure an AOT kernel rung in its one reusable Kbuild directory."""
import argparse
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def configure(source, work, fragments):
    source, work = Path(source).resolve(), Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    make = ['make', '-C', str(source), 'O='+str(work), 'LLVM=-18']
    subprocess.run([*make, 'tinyconfig'], check=True)
    subprocess.run([str(source/'scripts/kconfig/merge_config.sh'), '-m', '-O', str(work),
                    str(work/'.config'), *map(str, fragments)], check=True)
    # Honor only the tiny base and requested fragments. olddefconfig would
    # enable unrelated defaults when a fragment opens a new Kconfig menu.
    subprocess.run([*make, 'KCONFIG_ALLCONFIG='+str(work/'.config'), 'allnoconfig'], check=True)
    return work/'.config'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-source', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--fragment', type=Path, action='append',
                        help='ordered config fragments; defaults to the minimal AOT rung')
    args = parser.parse_args()
    fragments = args.fragment or [ROOT/'configs/busybox-minimal.config',
                                  ROOT/'configs/aot-minimal.config']
    configure(args.kernel_source, args.work, [p.resolve() for p in fragments])


if __name__ == '__main__':
    main()
