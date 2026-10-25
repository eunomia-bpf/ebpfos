#!/usr/bin/env python3
"""Check late read-call expansion and the actual void-result BTF ABI."""
import argparse
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('types', 'abi', 'packets', 'subprograms', 'units', 'btf', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True, env=env)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        r.check_returncode()

    fixture = Path(__file__).resolve().parent / 'fixtures/scalar_arg_packets.c'
    source = a.out / 'control.c'
    source.write_text('#define REWRITTEN_READ_CALL_CONTROL\n#include "' + str(fixture) + '"\n')
    run('source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                   source, '-o', a.out / 'source.bc'])
    run('prepare', [a.units.resolve(), '--input', a.out / 'source.bc',
                    '--out', a.out / 'prepared', '--prepare'])
    current = a.out / 'prepared/linked.bc'
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(a.btf.resolve()))
    for label, plugin, passes in (
            ('types', a.types, 'ebpfos-btf-types'),
            ('abi', a.abi, 'ebpfos-abi-debug'),
            ('packets', a.packets, 'ebpfos-scalar-arg-packets'),
            ('final', a.subprograms, 'ebpfos-component-subprograms')):
        output = a.out / (label + '.bc')
        run(label, ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
                    '-passes=' + passes + ',verify', current, '-o', output], env)
        current = output
    run('disassemble', ['llvm-dis-18', current, '-o', a.out / 'final.ll'])
    text = (a.out / 'final.ll').read_text()
    body = re.search(r'define [^\n]*@v_read_compare\([^\n]*\).*?\n}', text, re.S).group()
    call = re.search(r'call[^\n]*@bcmp\([^\n]*\) #(\d+)', body)
    assert call, 'the magnitude-observed source comparison must remain a real call'
    attributes = re.search(r'attributes #' + call[1] + r' = \{([^\n]*)}', text)[1]
    assert 'nobuiltin' in attributes, attributes
    assert 'scalar_tail' in body, 'the control must actually transport a read address in a word'
    function = re.search(r'define[^\n]*void @v_discarded_result\([^\n]*!dbg !(\d+)', text)
    assert function, 'the optimizer must discard the original integer result'
    scope = re.search(r'^!' + function[1] + r' = .*type: !(\d+)', text, re.M)[1]
    signature = re.search(r'^!' + scope + r' = !DISubroutineType\([^\n]*types: !(\d+)\)', text, re.M)[1]
    assert re.search(r'^!' + signature + r' = !\{null,', text, re.M), 'physical result must be void'
    assert 'void_result_abi v_discarded_result' in (a.out / 'abi.log').read_text()
    run('bpf-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                      current, '-o', a.out / 'program.o'])
    types = btf_types(a.out / 'program.o')
    name = '__wk_btf_' + b'v_discarded_result'.hex()
    function = next(t for t in types.values()
                    if t['kind'] == 12 and t['name'] == name)
    assert types[function['target']]['target'] == 0, 'binary BTF result must be void'
    run('abi-twice', ['opt-18', '-load-pass-plugin=' + str(a.abi.resolve()),
                     '-passes=ebpfos-abi-debug,verify', current, '-o', a.out / 'twice.bc'])
    run('abi-idempotence', ['llvm-diff-18', current, a.out / 'twice.bc'])
    run('native-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source,
                          '-o', a.out / 'native.bc'])
    run('native-before', ['opt-18', '-passes=verify', a.out / 'native.bc',
                          '-o', a.out / 'native-before.bc'])
    run('native-after', ['opt-18', '-load-pass-plugin=' + str(a.abi.resolve()),
                         '-passes=ebpfos-abi-debug,verify', a.out / 'native.bc',
                         '-o', a.out / 'native-after.bc'])
    assert (a.out / 'native-before.bc').read_bytes() == (a.out / 'native-after.bc').read_bytes()
    (a.out / 'summary.json').write_text(json.dumps(dict(
        late_builtin_disabled=True, actual_void_result=True, binary_btf_void=True,
        abi_idempotent=True, native_unchanged=True, kvm=False), indent=2) + '\n')
    print('read call retained; binary BTF result void; ABI idempotent')


if __name__ == '__main__':
    main()
