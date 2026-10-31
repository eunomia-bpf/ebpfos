"""Build the A1 guest drivers against the producer kernel's own userspace SDK."""
import argparse
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def build(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    library = output/'libbpf'
    env = dict(os.environ, TMPDIR='/var/tmp')
    library.mkdir(parents=True, exist_ok=True)
    subprocess.run(['make', '-s', '-C', str(source/'tools/lib/bpf'),
                    'OUTPUT='+str(library)+'/', str(library/'libbpf.a')], check=True, env=env)
    flags = ['clang-18', '-O2', '-Wall', '-static', '-ffunction-sections',
             '-fdata-sections', '-Wl,--gc-sections',
             '-I'+str(source/'tools/lib'), '-I'+str(source/'tools/include/uapi'),
             '-I'+str(source/'include/uapi')]
    for name in ['export', 'image_export', 'check_relocations']:
        inputs = [str(ROOT/'runtime/aot'/(name+'.c'))]
        if name == 'image_export':
            inputs.append(str(ROOT/'runtime/link/entry_bpf.c'))
        if name == 'check_relocations':
            inputs.append(str(ROOT/'runtime/aot/smoke.bpf.c'))
        subprocess.run([*flags, *inputs, str(library/'libbpf.a'),
                        '-lelf', '-lz', '-lzstd', '-o', str(output/name)], check=True, env=env)
    for name in ['smoke', 'symbols']:
        subprocess.run(['clang-18', '-target', 'bpf', '-mllvm', '-bpf-stack-size=32768',
                        '-O2', '-g', '-I'+str(source/'tools/lib'),
                        '-I'+str(library),
                        '-I'+str(source/'tools/include/uapi'),
                        '-I/usr/include/x86_64-linux-gnu',
                        '-c', str(ROOT/'runtime/aot'/(name+'.bpf.c')),
                        '-o', str(output/(name+'.bpf.o'))], check=True, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    build(args.kernel_source, args.output)


if __name__ == '__main__':
    main()
