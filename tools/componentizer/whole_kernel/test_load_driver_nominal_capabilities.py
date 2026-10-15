#!/usr/bin/env python3
"""Ordinary native inputs do not require enclosing-offset vocabulary; host only."""
import argparse
import ctypes
import gzip
import json
import os
from pathlib import Path
import re
import subprocess

SOURCE = r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
#ifdef IMAGE
struct node real_node;
struct bpf_subprog_arg_info { word has_btf_offset, btf_offset; };
struct bpf_subprog_arg_info vocabulary;
#endif
word nominal(struct node *p __attribute__((btf_decl_tag("arg:trusted"),
                                          btf_decl_tag("arg:nullable")))) {
  return p ? ++p->value : 0;
}
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    for key in ('baseline', 'driver', 'out'):
        p.add_argument('--' + key, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, env=env)
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(r.stdout + r.stderr))
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        assert b'ignoring invalid debug info' not in r.stderr
        return r.stdout.decode()

    source = a.out / 'source.c'
    source.write_text(SOURCE)
    run('source', ['clang-18', '-O2', '-g', '-target', 'bpf', '-emit-llvm', '-c',
                   source, '-o', a.out / 'source.bc'])
    run('image', ['clang-18', '-O2', '-g', '-target', 'bpf', '-DIMAGE', '-c',
                  source, '-o', a.out / 'image.o'])
    lib = ctypes.CDLL('libbpf.so.1')
    lib.btf__parse.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    lib.btf__parse.restype = ctypes.c_void_p
    lib.btf__add_struct.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
    lib.btf__add_struct.restype = ctypes.c_int
    lib.btf__raw_data.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint)]
    lib.btf__raw_data.restype = ctypes.c_void_p
    lib.btf__free.argtypes = [ctypes.c_void_p]
    # Duplicate vocabulary layouts model a composed kernel image. Retain the
    # existing complete layout; add one unrelated incomplete same-name record.
    raw = lib.btf__parse(os.fsencode(a.out / 'image.o'), None)
    assert raw and lib.btf__add_struct(raw, b'bpf_subprog_arg_info', 8) > 0
    size = ctypes.c_uint()
    data = lib.btf__raw_data(raw, ctypes.byref(size))
    assert data and size.value
    (a.out / 'mixed.btf').write_bytes(ctypes.string_at(data, size.value))
    lib.btf__free(raw)
    text = run('disassemble', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    head = next(line for line in text.splitlines() if line.startswith('define ') and '@nominal(' in line)
    scope = re.search(r'!dbg (!\d+)', head).group(1)
    scope_line = next(line for line in text.splitlines() if line.startswith(scope + ' ='))
    signature = re.search(r'type: (!\d+)', scope_line).group(1)
    signature_line = next(line for line in text.splitlines() if line.startswith(signature + ' ='))
    types = re.search(r'types: (!\d+)', signature_line).group(1)
    types_line = next(line for line in text.splitlines() if line.startswith(types + ' ='))
    pointer = re.findall(r'!\d+', types_line)[2]
    container = text.replace(head, head[:-1] + '!ebpfos.container.arguments !90000 {')
    container += '\n!90000 = !{!90001}\n!90001 = !{i64 0, ' + pointer + ', i64 0}\n'
    (a.out / 'container.ll').write_text(container)
    wrong = text.replace('name: "node",', 'name: "other_node",')
    (a.out / 'wrong.ll').write_text(wrong)
    results = []
    for case, source_name, image_name in [
        ('complete', 'source.bc', 'image.o'),
        ('mixed', 'source.bc', 'mixed.btf'),
        ('enclosing-mixed', 'container.ll', 'mixed.btf'),
        ('wrong-complete', 'wrong.ll', 'image.o'),
        ('wrong-mixed', 'wrong.ll', 'mixed.btf'),
    ]:
        outputs = {}
        logs = {}
        for arm, tool in [('before', a.baseline), ('after', a.driver)]:
            label = case + '-' + arm
            outputs[arm] = a.out / (label + '.bc')
            logs[arm] = run(label, [tool, '--input', a.out / source_name,
                '--entry', 'nominal', '--btf', a.out / image_name,
                '--out', outputs[arm]], {**os.environ,
                'EBPFOS_TYPE_BTF': str((a.out / image_name).resolve())})
            run(label + '-verify', ['opt-18', '-passes=verify', outputs[arm], '-disable-output'])
        run(case + '-body', ['llvm-diff-18', outputs['before'], outputs['after'], 'nominal'])
        changed = case == 'mixed'
        if changed:
            assert 'native_storage_input\t0\treal_node\t' in logs['after']
            assert 'native_storage_input' not in logs['before']
        else:
            run(case + '-unchanged', ['llvm-diff-18', outputs['before'], outputs['after']])
        if case.startswith(('enclosing-', 'wrong-')):
            assert 'native_storage_input' not in logs['after']
        results.append(dict(case=case,caller_changed=changed,original_body_equal=True,
                            executed=False))
    (a.out / 'summary.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results))


if __name__ == '__main__':
    main()
