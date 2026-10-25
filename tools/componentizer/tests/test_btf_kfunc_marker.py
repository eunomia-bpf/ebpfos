#!/usr/bin/env python3
"""Native registration markers do not erase checked pointer call types."""
import argparse
import json
import os
from pathlib import Path
import struct
import tempfile

from pathlib import Path
import subprocess
ROOT = Path(__file__).resolve().parents[3]
def run(*args, **kwargs):
    result = subprocess.run(list(map(str, args)), text=True, capture_output=True, **kwargs)
    if result.returncode: raise RuntimeError(result.stdout + result.stderr)
    return result
from test_abi_frame_types import btf_types

SOURCE = r'''
struct detail {
#ifdef WRONG_LAYOUT
    long other;
#else
    long value;
#endif
};
#ifndef FUNCTION_TAG
#define FUNCTION_TAG "source_function"
#endif
#ifndef PARAMETER_TAG
#define PARAMETER_TAG "source_parameter"
#endif
__attribute__((btf_decl_tag(FUNCTION_TAG)))
long forward_parameter(const struct detail *p __attribute__((btf_decl_tag(PARAMETER_TAG)))) {
#ifdef WRONG_LAYOUT
    return p->other;
#else
    return p->value;
#endif
}
'''


def tags(path, name):
    types = btf_types(path)
    target = next(i for i, entry in types.items()
                  if entry['kind'] == 12 and entry['name'] == name)
    return {(entry['name'], struct.unpack('<i', entry['payload'])[0])
            for entry in types.values() if entry['kind'] == 17 and entry['target'] == target}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='btf-kfunc-marker-') as directory:
        work = Path(directory)
        source = work / 'fixture.c'
        source.write_text(SOURCE)
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs',
                    'core', 'irreader', 'bitwriter').stdout.split()
        library = ROOT / '.build/libbpf-syscall-probe/build'
        inspector = work / 'inspect'
        run('clang++', ROOT / 'tools/componentizer/tests/test_btf_type_ir.cpp',
            '-I', ROOT / 'kernel/tools/lib', '-L', library, '-lbpf',
            '-Wl,-rpath,' + str(library), '-o', inspector, *flags)
        cases = [
            ('registration', 'bpf_kfunc', 'native_parameter', False, 0),
            ('parameter_marker', 'native_function', 'bpf_kfunc', False, 0),
        ]
        # A native parameter annotation remains unsupported in both cases.
        # The clean registration case uses a second fixture with no native
        # parameter annotation; the source annotations remain intact.
        native_plain = work / 'native.c'
        native_plain.write_text('''
struct detail { long value; };
#ifdef MARKER
__attribute__((btf_decl_tag("bpf_kfunc")))
#endif
#ifdef OTHER
__attribute__((btf_decl_tag("unknown_native_contract")))
#endif
long forward_parameter(const struct detail *p) { return p->value; }
''')
        for name, options, wrong, count in [
                ('plain', [], False, 1),
                ('marker', ['-DMARKER'], False, 1),
                ('marker_and_other', ['-DMARKER', '-DOTHER'], False, 0),
                ('other', ['-DOTHER'], False, 0),
                ('wrong_layout', ['-DMARKER'], True, 0)]:
            cases.append((name, options, native_plain, wrong, count))
        for case in cases:
            name = case[0]
            if isinstance(case[1], str):
                _, function_tag, parameter_tag, wrong, count = case
                native_source = source
                options = ['-DFUNCTION_TAG="' + function_tag + '"',
                           '-DPARAMETER_TAG="' + parameter_tag + '"']
            else:
                _, options, native_source, wrong, count = case
            native = work / (name + '-native.o')
            run('clang', '-O1', '-g', '-target', 'bpf', *options,
                '-c', native_source, '-o', native)
            before = tags(native, 'forward_parameter')
            if name == 'marker':
                assert before == {('bpf_kfunc', -1)}, before
            if name == 'parameter_marker':
                assert ('bpf_kfunc', 0) in before, before
            run('clang', '-O1', '-g', '-emit-llvm', *(['-DWRONG_LAYOUT'] if wrong else []),
                '-c', source, '-o', work / 'source.bc')
            run(inspector, '--add-component-root', work / 'source.bc', work / 'admission.bc')
            env = {**os.environ, 'EBPFOS_TYPE_BTF': str(native)}
            plugin = '-load-pass-plugin=' + str(args.plugin.resolve())
            first = json.loads(run('opt', plugin, '-passes=ebpfos-btf-call-types,verify',
                work / 'admission.bc', '-o', work / 'typed.bc', env=env).stdout)
            assert first['call_parameters'] == count, (name, first)
            second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-call-types,verify',
                work / 'typed.bc', '-o', work / 'twice.bc', env=env).stdout)
            assert second['call_parameters'] == 0, (name, second)
            for variant in ('typed', 'twice'):
                run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    work / (variant + '.bc'), '-o', work / (variant + '.o'))
            expected = {('source_function', -1), ('source_parameter', 0)}
            if count:
                expected.add(('arg:untrusted', 0))
            assert tags(work / 'typed.o', 'forward_parameter') == expected, name
            assert tags(work / 'twice.o', 'forward_parameter') == expected, name
            assert tags(native, 'forward_parameter') == before, name
            print(name, 'PASS', 'call_parameters=' + str(count), flush=True)


if __name__ == '__main__':
    main()
