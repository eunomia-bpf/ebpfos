#!/usr/bin/env python3
"""Freeze preserves address bits without bypassing read-use exclusions."""
import argparse
import json
import re
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
extern word unknown(const struct node *);
word chain(const struct node *p) { const struct node *n=p->next;return n?n->value:p->value; }
word compared(const struct node *p,const struct node *key) {
 const struct node *n=p->next;if(n>key)return n->value;return p->value;
}
word ordered(const struct node *p) { const struct node *n=*(struct node *volatile *)p;return n?*(const volatile word *)&n->value:p->value; }
const struct node *result(const struct node *p) { return p->next; }
word word_chain(const struct node *p) { return *(const word *)p->value; }
word word_writer(const struct node *p) { *(word *)p->value=17;return p->value; }
word writer(const struct node *p) { struct node *n=p->next;n->value=17;return n->value; }
word escape(const struct node *p) { return unknown(p->next); }
word atomic(const struct node *p) { const struct node *n=__atomic_load_n(&p->next,__ATOMIC_ACQUIRE);return n->value; }
word annotated(const struct node *p __attribute__((btf_decl_tag("arg:ctx")))) { return p->next->value; }
word narrow(const struct node *p) { unsigned bits=(unsigned)(word)p->next;return *(const word *)(word)bits; }
'''


def freeze_reads(text, names, word_loads=False):
    """Add actual LLVM freeze operations to defined control values only.

    Native control inputs initialize every pointer. A freeze of these defined
    bits is identical to the original C value, as in ordinary optimization.
    Product lowering must preserve it and still inspect every subsequent use.
    """
    for name in names:
        pattern = r'^define[^\n]*@' + re.escape(name) + r'\(.*?^}'
        original = re.search(pattern, text, re.M | re.S).group()
        lines = original.splitlines()
        arg = re.search(r'\(ptr[^%]*(%[\w.]+)', lines[0])[1]
        # Use named SSA values so inserted instructions do not renumber the
        # producer's numbered registers and basic blocks.
        def replace(line, old, new):
            return re.sub(re.escape(old) + r'(?![\w.])', lambda _: new, line)
        body = [replace(line, arg, '%frozen.input') for line in lines[1:-1]]
        changed = [lines[0], '  %frozen.input = freeze ptr ' + arg]
        replacements = []
        for line in body:
            for old, new in replacements:
                line = replace(line, old, new)
            changed.append(line)
            load = re.match(r'\s*(%[\w.]+) = load (?:volatile )?(ptr|i64),', line)
            if load and load[2] == 'i64' and not word_loads:
                load = None
            if load:
                name = '%frozen.link.' + str(len(replacements))
                location = re.search(r'!dbg (!\d+)', line)
                changed.append('  ' + name + ' = freeze ' + load[2] + ' ' + load[1]
                    + (', !dbg ' + location[1] if location else ''))
                replacements.append((load[1], name))
        changed.append(lines[-1])
        text = text.replace(original, '\n'.join(changed))
    return text


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'baseline-plugin', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        r.check_returncode()
        return r.stdout

    def body(text, name):
        return re.search(r'^define[^\n]*@' + name + r'\(.*?^}', text, re.M | re.S).group()

    (a.out / 'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-delete-null-pointer-checks',
        '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    original = run('source-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    selected = {'chain': 2, 'compared': 2, 'ordered': 3, 'result': 1, 'word_chain': 2}
    excluded = ['writer', 'word_writer', 'escape', 'atomic', 'annotated', 'narrow']
    # O1 spells the C truncation as an i64 mask, which is already supported
    # address-bit arithmetic. Exercise a genuine narrow LLVM round trip too.
    narrow = body(original, 'narrow')
    original = original.replace(narrow, narrow.replace('to i64', 'to i32')
        .replace('and i64', 'and i32').replace('4294967295', '65535')
        .replace('inttoptr i64', 'inttoptr i32').replace('metadata i64', 'metadata i32'))
    frozen = freeze_reads(original, [*selected, *excluded], word_loads=True)
    (a.out / 'frozen.ll').write_text(frozen)
    observed = {}
    for label, plugin in [('baseline', a.baseline_plugin), ('repaired', a.plugin)]:
        output = a.out / (label + '.bc')
        run(label, ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
            '-passes=ebpfos-btf-read-chains,verify', a.out / 'frozen.ll', '-o', output])
        text = run(label + '-ir', ['llvm-dis-18', output, '-o', '-'])
        observed[label] = {}
        for name in [*selected, *excluded]:
            target = body(text, name)
            count = target.count('call i64 @__ebpfos_read_')
            observed[label][name] = count
            assert count == (selected.get(name, 0) if label == 'repaired' else 0), (label, name, count)
            # Preserve freeze operations, comparisons, guards and actual stores.
            normalize = lambda line: re.sub(r'%[0-9]+', '%ssa', line.split(', !')[0])
            normalized = '\n'.join(map(normalize, target.splitlines()))
            for line in body(frozen, name).splitlines():
                if any(op in line for op in (' = freeze ', 'icmp ', 'br i1', 'store ')):
                    assert normalize(line) in normalized, (label, name, line)
        if label == 'repaired':
            run('repeat', ['opt-18', '-load-pass-plugin=' + str(plugin.resolve()),
                '-passes=ebpfos-btf-read-chains,verify', output, '-o', a.out / 'twice.bc'])
            twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
            for name in [*selected, *excluded]:
                assert body(text, name) == body(twice, name), name
    summary = dict(selected=selected, excluded=excluded, reads=observed,
        freezes_comparisons_guards_stores_preserved=True, idempotent=True,
        execution_claim=False, admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
