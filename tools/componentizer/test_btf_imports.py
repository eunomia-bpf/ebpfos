#!/usr/bin/env python3
"""Native import declarations recover precise BTF after an erased IR fallback."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from test_elf_types import sections
from test_abi_frame_types import btf_types

ROOT = Path(__file__).resolve().parents[2]
SOURCE = r'''
struct child { unsigned long value; struct child *next; };
#ifdef NATIVE_BTF
struct child *native_import(struct child *p) { return p->next; }
const struct child *native_const(const struct child *p) { return p->next; }
struct child *native_tag(struct child __attribute__((btf_type_tag("borrowed"))) *p) { return p->next; }
#else
#ifdef WRONG_ABI
extern struct child *native_import(unsigned long p) __attribute__((section(".ksyms")));
#else
extern struct child *native_import(struct child *p) __attribute__((section(".ksyms")));
#endif
extern const struct child *native_const(const struct child *p) __attribute__((section(".ksyms")));
extern struct child *native_tag(struct child *p) __attribute__((section(".ksyms")));
#endif
struct child *call_import(struct child *p) {
#ifdef WRONG_ABI
  return native_import((unsigned long)p);
#else
  return native_import(p);
#endif
}
const struct child *call_const(const struct child *p) { return native_const(p); }
struct child *call_tag(struct child *p) { return native_tag(p); }
'''


def run(*args, **kwargs):
    proc = subprocess.run(list(map(str, args)), capture_output=True, text=True, **kwargs)
    if proc.returncode:
        raise RuntimeError(proc.stdout + proc.stderr)
    return proc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='btf-imports-') as directory:
        out = Path(directory)
        (out / 'source.c').write_text(SOURCE)
        run('clang', '-O1', '-g', '-target', 'bpf', '-DNATIVE_BTF', '-c', out / 'source.c', '-o', out / 'native.o')
        assert any(t['kind'] == 18 and t['name'] == 'borrowed' for t in btf_types(out / 'native.o').values())
        flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'irreader', 'bitwriter').stdout.split()
        lib = ROOT / '.build/libbpf-syscall-probe/build'
        run('clang++', ROOT / 'tools/componentizer/test_btf_type_ir.cpp', '-I', ROOT / 'kernel/tools/lib',
            '-L', lib, '-lbpf', '-Wl,-rpath,' + str(lib), '-o', out / 'inspect', *flags)
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(out / 'native.o')}
        plugin = '-load-pass-plugin=' + str(args.plugin.resolve())
        reports = []
        for wrong in (False, True):
            name = 'wrong' if wrong else 'source'
            run('clang', '-O1', '-g', '-emit-llvm', '-c', *(['-DWRONG_ABI'] if wrong else []),
                out / 'source.c', '-o', out / (name + '.bc'))
            precise = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / (name + '.bc'), '-o', out / 'missing-recovered.bc', env=env).stdout)
            assert precise['import_prototypes'] == 1, precise  # omitted pointer tag
            run('opt', '-strip-debug', out / (name + '.bc'), '-o', out / 'missing.bc')
            missing = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'missing.bc', '-o', out / 'missing-recovered.bc', env=env).stdout)
            assert missing['import_prototypes'] == (2 if wrong else 3), missing
            run(out / 'inspect', '--erase-imports', out / (name + '.bc'), out / 'erased.bc')
            report = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'erased.bc', '-o', out / 'typed.bc', env=env).stdout)
            assert report['import_prototypes'] == (2 if wrong else 3), report
            reports.append(report)
            second = json.loads(run('opt', plugin, '-passes=ebpfos-btf-types,verify',
                out / 'typed.bc', '-o', out / 'twice.bc', env=env).stdout)
            assert second['import_prototypes'] == 0, second
            for variant in ('erased', 'typed', 'twice'):
                run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    out / (variant + '.bc'), '-o', out / (variant + '.o'))
            control = sections((out / 'erased.o').read_bytes())[1]
            typed = sections((out / 'typed.o').read_bytes())[1]
            twice = sections((out / 'twice.o').read_bytes())[1]
            assert typed['.BTF'][1] == twice['.BTF'][1]
            assert control['.BTF'][1] != typed['.BTF'][1]
            assert all(data == typed[section][1] for section, (header, data) in control.items() if header[2] & 4)
            if not wrong:
                run(out / 'inspect', out / 'native.o', out / 'typed.bc', out / 'typed.o', 'imports')
        print(json.dumps(reports))
        print('Erased native import pointers, qualifiers and tags recovered in emitted BTF; mismatched ABI skipped; repeat is idempotent; executable bytes unchanged')


if __name__ == '__main__':
    main()
