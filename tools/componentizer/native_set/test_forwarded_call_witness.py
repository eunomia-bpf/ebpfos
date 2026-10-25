#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compose object contracts through checked source aliases; host LLVM controls."""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--baseline', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(name, argv, env=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, env=env)
        commands.append(dict(name=name, argv=argv, rc=result.returncode))
        (args.out/(name+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
        (args.out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        result.check_returncode()
        return result.stdout.decode()

    (args.out/'native.c').write_text('''struct scalar { unsigned long bits[1]; };
__attribute__((btf_decl_tag("bpf_kfunc")))
long consume(const struct scalar *p, long code __attribute__((btf_decl_tag("arg:max:255")))) {
  return p->bits[0] + code;
}
''')
    (args.out/'source.c').write_text('''struct scalar { unsigned long bits[1]; };
extern long consume(const struct scalar *, long);
long direct(const struct scalar *p, long code) { return consume(p, code); }
long guarded(const struct scalar *p, long code) { return p ? consume(p, code) : 9; }
long explicit_read(const struct scalar *p __attribute__((btf_decl_tag("arg:untrusted"))), long code) {
  return p ? consume(p, code) : 9;
}
''')
    (args.out/'native.def').write_text('NATIVE_FUNCTION(consume, consume, 0)\n')
    run('native', ['clang-18', '-target', 'bpf', '-O2', '-g', '-c',
                   args.out/'native.c', '-o', args.out/'native.o'])
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                   args.out/'source.c', '-o', args.out/'source.bc'])
    env = dict(os.environ, EBPFOS_TYPE_BTF=str((args.out/'native.o').resolve()),
               EBPFOS_NATIVE_SET=str((args.out/'native.def').resolve()))
    plugin = '-load-pass-plugin='+str(args.plugin.resolve())
    run('imports', ['opt-18', plugin, '-passes=ebpfos-native-set,verify',
                    args.out/'source.bc', '-o', args.out/'imports.bc'], env)
    text = run('imports-text', ['llvm-dis-18', args.out/'imports.bc', '-o', '-'])
    call = next(line for line in text.splitlines() if 'call ' in line and '@consume(' in line)
    ident = re.search(r'!ebpfos.native.entry !(\d+)', call)[1]
    record = re.search(r'^!'+ident+r' = !\{([^\n]+)\}', text, re.M)[1]
    alias = re.sub(r'^!"[^"]+"', '!"source_alias"', record)
    # Only call records change. The declaration keeps its checked native key.
    aliased = '\n'.join(re.sub(r'!ebpfos.native.entry !\d+', '!ebpfos.native.entry !90000', line)
                        if 'call ' in line and '@consume(' in line else line
                        for line in text.splitlines())+'\n'
    cases = [
        ('source-alias', alias, True),
        ('wrong-target', alias.replace('!"consume"', '!"other_target"'), False),
        ('wrong-function', re.sub(r'i32 (\d+)', 'i32 999999', alias, count=1), False),
        ('wrong-prototype', re.sub(r'i32 (\d+)$', 'i32 999999', alias), False),
        ('empty-source', alias.replace('!"source_alias"', '!""'), False),
        ('wrong-id-width', alias.replace('i32 ', 'i64 ', 1), False),
        ('missing-record', None, True),
    ]
    outcomes = []
    for name, record, valid in cases:
        incoming = aliased
        if record is None:
            incoming = incoming.replace(', !ebpfos.native.entry !90000', '')
        else:
            incoming += '!90000 = !{'+record+'}\n'
        source = args.out/(name+'.ll')
        source.write_text(incoming)
        output = args.out/(name+'.bc')
        run(name, ['opt-18', plugin, '-passes=ebpfos-btf-native-object-arguments,verify',
                   source, '-o', output], env)
        run(name+'-object', ['llc-18', '-mtriple=bpf', '-filetype=obj', output,
                            '-o', args.out/(name+'.o')])
        records = btf_types(args.out/(name+'.o'))
        names = {i:r['name'] for i, r in records.items() if r['kind']==12}
        trusted = {names.get(r['target']) for r in records.values()
                   if r['kind']==17 and r['name']=='arg:trusted'}
        expected = valid and (not args.baseline or name=='missing-record')
        for function in ['direct', 'guarded']:
            assert (function in trusted)==expected, (name, function, trusted, expected)
        assert 'explicit_read' not in trusted, (name, trusted)
        run(name+'-bodies', ['llvm-diff-18', source, output])
        outcomes.append(dict(case=name, checked_call=valid, inferred_trusted=expected,
                             source_instructions_changed=0, explicit_read_preserved=True))
    result = dict(cases=outcomes, checks=len(cases)*4, baseline=args.baseline, KVM=False)
    (args.out/'summary.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
