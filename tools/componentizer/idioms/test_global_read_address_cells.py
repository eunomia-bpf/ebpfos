#!/usr/bin/env python3
"""Global address cells retain their loads; only complete read graphs lower."""
import argparse
import json
import re
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
struct holder { word guard; const word *volatile value; volatile word bits; };
struct directory { word prefix; struct holder entries[2]; word suffix; };
struct directory directory;
const word *volatile pointer_array[2];
word backing;
const volatile struct holder frozen = {0, &backing, 0};
struct tagged { const word __attribute__((btf_type_tag("rcu"))) *value; } tagged;
struct declared { const word *value __attribute__((btf_decl_tag("ref:owned"))); } declared;
union variant { const word *value; word bits; } variant;
extern struct holder foreign;
extern word unknown(const word *);
word nested(void) { const word *p=directory.entries[1].value; return p ? *p : 0; }
word encoded(void) { word n=directory.entries[1].bits; return n ? *(const word *)(n&~7UL) : 0; }
word array(void) { const word *p=pointer_array[1]; return p ? *p : 0; }
word constant(void) { const word *p=frozen.value; return p ? *p : 0; }
word owned_type(void) { const word *p=tagged.value; return p ? *p : 0; }
word owned_member(void) { const word *p=declared.value; return p ? *p : 0; }
word atomic(void) { const word *p=__atomic_load_n(&directory.entries[1].value,__ATOMIC_ACQUIRE); return p ? *p : 0; }
word writer(word n) { word *p=(word *)directory.entries[1].value; if(p)*p=n; return n; }
word opaque(void) { return unknown(directory.entries[1].value); }
word union_read(void) { const word *p=variant.value; return p ? *p : 0; }
word external(void) { const word *p=foreign.value; return p ? *p : 0; }
word dynamic(word n) { const word *p=pointer_array[n&1]; return p ? *p : 0; }
word partial(void) { const word *p=*(const word *const *)((const char *)&directory+1); return p ? *p : 0; }
'''

INDEXED_SOURCE = r'''
struct tagged tagged_array[2];
word indexed_record(word n) { const word *p=directory.entries[n&1].value; return p ? *p : 0; }
word indexed_bits(word n) { word p=directory.entries[n&1].bits; return p ? *(const word *)(p&~7UL) : 0; }
word guarded(word n) { if(n>=2)return 0; const word *p=pointer_array[n]; return p ? *p : 0; }
word signed_guarded(long n) { if(n<0 || n>=2)return 0; const word *p=pointer_array[n]; return p ? *p : 0; }
word unbounded(word n) { const word *p=pointer_array[n]; return p ? *p : 0; }
word outside(word n) { const word *p=pointer_array[n&3]; return p ? *p : 0; }
word mixed_cells(word n) { const word *p=*(const word *const *)((const char *)&directory.entries[0]+(n&1)*8); return p ? *p : 0; }
word misaligned(word n) { const word *p=*(const word *const *)((const char *)&pointer_array+(n&1)*8+1); return p ? *p : 0; }
word indexed_atomic(word n) { const word *p=__atomic_load_n(&pointer_array[n&1],__ATOMIC_ACQUIRE); return p ? *p : 0; }
word indexed_tagged(word n) { const word *p=tagged_array[n&1].value; return p ? *p : 0; }
word indexed_write(word n) { word *p=(word *)pointer_array[n&1]; if(p)*p=n; return n; }
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'baseline-plugin', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--indexed', action='store_true')
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, returncode=result.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        result.check_returncode()
        return result.stdout

    def body(text, name):
        return re.search(r'^define[^\n]*@' + name + r'\(.*?^}', text, re.M | re.S).group()

    (a.out / 'source.c').write_text(SOURCE + (INDEXED_SOURCE if a.indexed else ''))
    target = [] if a.indexed else ['-target', 'bpf', '-mcpu=v3']
    run('source', ['clang-18', *target, '-O1', '-g', '-emit-llvm', '-c',
                   a.out / 'source.c', '-o', a.out / 'native.bc'])
    run('retarget', ['opt-18', '-mtriple=bpf', '-passes=verify',
                     a.out / 'native.bc', '-o', a.out / 'source.bc'])
    original = run('source-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    positive = ('nested', 'encoded', 'array', 'constant')
    excluded = ('owned_type', 'owned_member', 'atomic', 'writer', 'opaque',
                'union_read', 'external', 'dynamic', 'partial')
    existing = positive
    if a.indexed:
        positive += ('dynamic', 'indexed_record', 'indexed_bits', 'guarded', 'signed_guarded')
        excluded = tuple(n for n in excluded if n != 'dynamic') + (
            'unbounded', 'outside', 'mixed_cells', 'misaligned', 'indexed_atomic',
            'indexed_tagged', 'indexed_write')
    for label, plugin in [('baseline', a.baseline_plugin), ('repaired', a.plugin)]:
        output = a.out / (label + '.bc')
        run(label, ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
                    '-passes=ebpfos-btf-read-chains,verify', a.out / 'source.bc', '-o', output])
        text = run(label + '-ir', ['llvm-dis-18', output, '-o', '-'])
        for name in (*positive, *excluded):
            target = body(text, name)
            expected = name in positive if label == 'repaired' else a.indexed and name in existing
            assert ('call i64 @__ebpfos_read_' in target) == expected, (label, name)
            # The mapped cell load and its original volatility/order survive.
            cell = next(line.strip().split(', !')[0] for line in body(original, name).splitlines()
                        if re.search(r'load (?:volatile |atomic )?(?:ptr|i64),', line))
            assert cell in target, (label, name, cell)
        if label == 'repaired':
            run('repeat', ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
                           '-passes=ebpfos-btf-read-chains,verify', output, '-o', a.out / 'twice.bc'])
            twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
            for name in (*positive, *excluded):
                assert body(text, name) == body(twice, name), name
    summary = dict(positive_cells=list(positive), excluded_cells=list(excluded),
                   cell_loads_and_ordering_preserved=True, complete_graphs_rechecked=True,
                   repeat_does_not_rewrite_cells=True, stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
