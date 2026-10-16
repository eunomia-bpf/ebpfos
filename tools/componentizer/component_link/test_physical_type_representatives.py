#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Equivalent LLVM storage types keep separate globals; incompatible shapes refuse."""
import argparse
import csv
import ctypes
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--previous', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []

    def run(label, argv, accepted=True):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (args.out / (label + '.json')).write_text(json.dumps(dict(
            argv=argv, rc=result.returncode, stdout=result.stdout, stderr=result.stderr)))
        assert (result.returncode == 0) == accepted, (label, result.stdout, result.stderr)
        return result

    def fixture(label, declaration, member, accepted=True, provider_declaration=None):
        folder = args.out / label
        folder.mkdir(exist_ok=True)
        # Three destination identified types with the same complete physical
        # shape face one provider type. The globals must remain three objects.
        caller = ''.join('struct ' + tag + ' {' + declaration + '};\n'
                         for tag in ['one', 'two', 'three'])
        caller += 'struct one first; struct two second; struct three third;\n'
        caller += 'extern long z_provider(long);\n'
        caller += '''long a_root(long x) {
 first.MEMBER=x+3; second.MEMBER=x^9; third.MEMBER=x-11;
 long y=z_provider(x);
 return y+3*first.MEMBER+5*second.MEMBER+7*third.MEMBER+
 ((void*)&first==(void*)&second)+((void*)&second==(void*)&third);
}\n'''.replace('MEMBER', member)
        provider = 'struct shared {' + (provider_declaration or declaration) + '};\n'
        provider += 'extern struct shared first,second,third;\n'
        provider += '''long z_provider(long x) {
 long y=(first.MEMBER^second.MEMBER)+third.MEMBER+x;
 first.MEMBER+=17; second.MEMBER^=31; third.MEMBER-=23;
 return y;
}\n'''.replace('MEMBER', member)
        for name, text in [('caller', caller), ('provider', provider)]:
            (folder / (name + '.c')).write_text(text)
            run(label+'-'+name, ['clang-18', '-O1', '-g', '-fPIC', '-emit-llvm',
                                 '-c', folder/(name+'.c'), '-o', folder/(name+'.bc')])
        (folder/'members').write_text('a_root\nz_provider\n')
        (folder/'units.tsv').write_text('function\tunit\na_root\tcaller.bc\nz_provider\tprovider.bc\n')
        common = ['--compiled-units', '--members', folder/'members', '--units', folder/'units.tsv',
                  '--entry', 'a_root', '--out', folder/'joined.bc', '--graph', folder/'graph.tsv']
        previous = run(label+'-previous', [args.previous.resolve(), *common], False)
        assert 'component unit data type mismatch:' in previous.stderr
        result = run(label+'-current', [args.linker.resolve(), *common], accepted)
        pairs = 0
        if accepted:
            run(label+'-verify', ['opt-18', '-passes=verify', folder/'joined.bc', '-disable-output'])
            # Every shared symbol still denotes exactly one distinct object.
            ir = run(label+'-ir', ['llvm-dis-18', folder/'joined.bc', '-o', '-']).stdout
            for symbol in ['first', 'second', 'third']:
                assert sum(line.startswith('@'+symbol+' =') for line in ir.splitlines()) == 1
            for variant, inputs in [('native', [folder/'caller.c',folder/'provider.c']),
                                    ('joined', [folder/'joined.bc'])]:
                run(label+'-'+variant, ['clang-18', '-shared', '-fPIC', *inputs,
                                         '-o', folder/(variant+'.so')])
            functions = [ctypes.CDLL(str((folder/(variant+'.so')).resolve())).a_root
                         for variant in ['native', 'joined']]
            for function in functions:
                function.argtypes = [ctypes.c_long]
                function.restype = ctypes.c_long
            for value in range(-2048, 2049):
                assert functions[0](value) == functions[1](value), (label, value)
                pairs += 1
        else:
            assert 'component unit data type mismatch:' in result.stderr
        rows.append(dict(case=label,accepted=int(accepted),previous_accepted=0,host_pairs=pairs))

    fixture('scalar', 'long word;', 'word')
    fixture('array', 'long word[3];', 'word[1]')
    fixture('nested', 'struct { long value; char padding[8]; } word;', 'word.value')
    fixture('tail-padding', 'long word; char byte;', 'word')
    fixture('field-width', 'long word;', 'word', False, 'int word; int padding;')
    fixture('array-length', 'long word[3];', 'word[1]', False, 'long word[4];')
    fixture('array-element-width', 'long word[3];', 'word[1]', False, 'int word[6];')
    # Packed membership has the same total byte size but a distinct LLVM shape.
    folder=args.out/'packed-refusal';folder.mkdir(exist_ok=True)
    (folder/'caller.ll').write_text('''target triple = "x86_64-pc-linux-gnu"
%a = type { i64 }
%b = type { i64 }
@first = global %a zeroinitializer
@second = global %b zeroinitializer
declare i64 @z_provider(i64)
define i64 @a_root(i64 %x) { %v = call i64 @z_provider(i64 %x)
ret i64 %v }
''')
    (folder/'provider.ll').write_text('''target triple = "x86_64-pc-linux-gnu"
%shared = type <{ i64 }>
@first = external global %shared
@second = external global %shared
define i64 @z_provider(i64 %x) { %v = load i64, ptr @second
ret i64 %v }
''')
    for name in ['caller','provider']:
        run('packed-'+name,['llvm-as-18',folder/(name+'.ll'),'-o',folder/(name+'.bc')])
    (folder/'members').write_text('a_root\nz_provider\n')
    (folder/'units.tsv').write_text('function\tunit\na_root\tcaller.bc\nz_provider\tprovider.bc\n')
    result=run('packed-refusal',[args.linker.resolve(),'--compiled-units','--members',folder/'members',
               '--units',folder/'units.tsv','--out',folder/'joined.bc','--graph',folder/'graph.tsv'],False)
    assert 'component unit data type mismatch:' in result.stderr
    rows.append(dict(case='packed-refusal',accepted=0,previous_accepted=0,host_pairs=0))
    with (args.out/'controls.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows),bounded_host_pairs=sum(x['host_pairs']for x in rows),
                          scope='host LLVM physical storage diagnostics; nominal source/BTF checks unchanged')))


if __name__ == '__main__':
    main()
