#!/usr/bin/env python3
"""Recover promoted source pointer identities across private callers."""
import argparse
import json
import re
import subprocess
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / 'idioms/fixtures/readonly_chain.c'


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('tool', 'baseline-tool', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        result.check_returncode()
        return result.stdout

    source = a.out / 'source.c'
    source.write_text('#define PRIVATE_POINTER_PROJECTION_CONTROL\n' + FIXTURE.read_text())
    run('source', ['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks',
                   '-emit-llvm', '-c', source, '-o', a.out / 'source.bc'])
    run('promote', ['opt-18', '-passes=deadargelim,cgscc(argpromotion),verify',
                    a.out / 'source.bc', '-o', a.out / 'promoted.bc'])
    before = run('before-ir', ['llvm-dis-18', a.out / 'promoted.bc', '-o', '-'])

    def project(label, tool, source, records=False):
        output = a.out / (label + '.bc')
        result = json.loads(run(label, [tool.resolve(), '--input', source,
            '--project', *(['--records'] if records else []), '--out', output]))
        functions = {f['function']: f for f in result['functions']}
        return functions, run(label + '-ir', ['llvm-dis-18', output, '-o', '-'])

    baseline, _ = project('baseline', a.baseline_tool, a.out / 'promoted.bc')
    repaired, after = project('repaired', a.tool, a.out / 'promoted.bc')
    assert baseline['v_projected_leaf']['actual_arguments'] == 2
    assert baseline['v_projected_leaf']['debug_arguments'] == 3
    for name in ('v_projected_forward', 'v_projected_leaf'):
        assert repaired[name]['actual_arguments'] == repaired[name]['debug_arguments'] == 2
    assert 'promoted_pointer_abi v_projected_leaf pointers=1' in (a.out / 'repaired.log').read_text()
    assert 'arg:trusted' not in after and 'arg:nonnull' not in after
    instructions = lambda text: [re.sub(r',? ![\w.-]+ !\d+', '', line).rstrip(', ')
        for line in text.splitlines() if (line.startswith('define ') or line.startswith('  '))
        and '@llvm.dbg.' not in line]
    assert instructions(before) == instructions(after)
    _, twice = project('repeat', a.tool, a.out / 'repaired.bc')
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    records, _ = project('records', a.tool, a.out / 'promoted.bc', records=True)
    assert records == repaired

    entry = re.search(r'^define[^\n]*@v_projected_entry\(.*?^}', before, re.M | re.S).group()
    leaf = re.search(r'^define[^\n]*@v_projected_leaf\(.*?^}', before, re.M | re.S).group()
    public = before.replace('define internal fastcc i64 @v_projected_forward',
                            'define dso_local fastcc i64 @v_projected_forward')
    public = re.sub(r'(!DISubprogram\(name: "v_projected_forward"[^\n]*)DISPFlagLocalToUnit \| ',
                    r'\1', public)
    missing = before.replace(entry, entry.replace('metadata ptr %0,', 'metadata ptr undef,'))
    formal = re.search(r'@v_projected_leaf\(ptr[^%]*(%[\w.]+), i64[^%]*(%[\w.]+)', leaf)
    location = re.search(r'!dbg (!\d+)', leaf.split('{', 1)[1])[1]
    cycle = before.replace(leaf, leaf.replace('\n',
        f'\n  %cycle = call fastcc i64 @v_projected_leaf(ptr {formal[1]}, i64 {formal[2]}), !dbg {location}\n', 1))
    variants = {
        'missing_binding': missing,
        'public_caller': public,
        'escaping_caller': before + '\n@escaping = global ptr @v_projected_forward\n',
        'cycle': cycle,
        'union': before.replace('tag: DW_TAG_structure_type, name: "read_group"',
                                'tag: DW_TAG_union_type, name: "read_group"'),
        'partial_cell': re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "root"[^\n]*)size: 64',
                               r'\1size: 32', before),
        'annotated_cell': re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "root"[^\n]*)(\))',
             r'\1, annotations: !9999\2', before)
             + '\n!9999 = !{!9998}\n!9998 = !{!"btf_decl_tag", !"owned"}\n',
    }
    for name, text in variants.items():
        assert text != before, name
        path = a.out / (name + '.ll')
        path.write_text(text)
        functions, _ = project(name, a.tool, path)
        assert functions['v_projected_leaf']['debug_arguments'] == 3, name
    # Another real caller's field has a different source pointee. Physical
    # opaque-pointer agreement must not erase that contradiction.
    source.write_text(source.read_text() + '''
struct other_node { word different; };
struct other_group { const struct other_node *root; word unused; };
word conflicting_entry(const struct other_group *g, word salt) {
    return v_projected_forward((const struct read_group *)g, salt, (void *)0);
}
''')
    run('conflict-source', ['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks',
        '-emit-llvm', '-c', source, '-o', a.out / 'conflict-source.bc'])
    run('conflict-promote', ['opt-18', '-passes=deadargelim,cgscc(argpromotion),verify',
        a.out / 'conflict-source.bc', '-o', a.out / 'conflict-promoted.bc'])
    functions, _ = project('conflicting_callers', a.tool, a.out / 'conflict-promoted.bc')
    assert functions['v_projected_leaf']['debug_arguments'] == 3
    summary = dict(projected=['v_projected_forward', 'v_projected_leaf'],
        excluded=list(variants) + ['conflicting_callers'], instructions_preserved=True, idempotent=True,
        debug_records=True, admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
