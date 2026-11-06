"""Build the A1 guest drivers against the producer kernel's own userspace SDK."""
import argparse
import sys
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def build(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, ROOT/'tools/toolchain/__main__.py',
               '--kernel-source', source, '--output', output]
    for name in ('export', 'image_export', 'smoke.bpf.o', 'symbols.bpf.o'):
        command += ['--target', name]
    subprocess.run(command, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    build(args.kernel_source, args.output)


if __name__ == '__main__':
    main()
