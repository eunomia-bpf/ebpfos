#!/usr/bin/env python3
"""Preserve per-CPU source facts across early live binding; host only."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

SOURCE = '''
unsigned long state __attribute__((section(".data..percpu"))) = 7;
long root(void) {
    unsigned long value;
    asm volatile("movq %%gs:%1, %0" : "=r"(value) : "m"(state));
    return value;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('globals-plugin', 'machine-plugin', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (args.out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    with tempfile.TemporaryDirectory(prefix='lk-percpu-binding-') as directory:
        work = Path(directory)
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        run('clang', '-O1', '-g', '-c', work / 'source.c', '-o', work / 'image.o')
        run('pahole', '-J', work / 'image.o')
        (work / 'symbols.tsv').write_text('state\t1000\n')
        env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(work / 'symbols.tsv'),
               'EBPFOS_ROUTE_BTF': str(work / 'image.o')}
        common = ['opt', '-load-pass-plugin=' + str(args.globals_plugin.resolve()),
                  '-load-pass-plugin=' + str(args.machine_plugin.resolve())]
        objects = []
        for name, passes in [('late', 'u-machine-imports,ebpfos-native-globals,verify'),
                             ('early', 'ebpfos-native-globals,ebpfos-native-globals,u-machine-imports,ebpfos-native-globals,verify')]:
            run(*common, '-passes=' + passes, work / 'source.bc', '-o', work / (name + '.bc'), env=env)
            obj = work / (name + '.o')
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (name + '.bc'), '-o', obj)
            data = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--sections', obj).stdout)[0]
            text = next(s['Section'] for s in data['Sections'] if s['Section']['Name']['Name'] == '.text')
            # Read executable bytes; do not transform or rewrite the ELF.
            objects.append(obj.read_bytes()[text['Offset']:text['Offset'] + text['Size']])
        assert objects[0] == objects[1], 'early binding must emit the same machine instructions'
        # A gs access with no source per-CPU storage convention stays unsupported.
        (work / 'ordinary.c').write_text(SOURCE.replace('.data..percpu', '.data..ordinary'))
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'ordinary.c', '-o', work / 'ordinary.bc')
        run(*common, '-passes=ebpfos-native-globals,u-machine-imports,verify', work / 'ordinary.bc',
            '-o', work / 'unsupported.bc', env=env)
        failure = run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'unsupported.bc',
                      '-o', work / 'unsupported.o', ok=False)
        assert failure.returncode, 'ordinary storage must not be inferred as per-CPU'
    print('LK_PERCPU_BINDING_HOST_PASS early/repeated live binding and normal late binding emit identical executable bytes; unclassified gs storage refused; KVM unmeasured')


if __name__ == '__main__':
    main()
