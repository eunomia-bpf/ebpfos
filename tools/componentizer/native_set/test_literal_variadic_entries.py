from tests.compiler.run_case import helper_command
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One literal-format ABI family, with pointer-identity fallback controls."""
import argparse
import base64
import json
import re
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('tool', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); w = a.out.resolve(); w.mkdir(parents=True, exist_ok=True); commands = []

    def run(label, argv):
        argv = list(map(str, argv)); r = subprocess.run(helper_command(argv), capture_output=True)
        (w / (label + '.log')).write_bytes(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (w / 'commands.json').write_text(json.dumps(commands, indent=2))
        r.check_returncode(); return r.stdout.decode()

    legacy = w / 'legacy'
    run('legacy-family', ['python3', Path(__file__).with_name('test_variadic_word_entries.py'),
                          '--tool', a.tool, '--out', legacy])
    wide = w / 'wide'; wide.mkdir(exist_ok=True)
    run('wide-unit', ['llvm-extract-18', '--recursive', r'--rglob=\.str.*', '--func=entry_wide',
                      legacy / 'fixed.bc', '-o', wide / 'entry.bc'])
    run('wide-profile', [a.tool, 'inventory-literal', wide, w / 'wide.json'])
    profiles = json.loads((legacy / 'profiles.json').read_text()) + json.loads((w / 'wide.json').read_text())
    assert len(profiles) == 9 and not any(x['reason'] for x in profiles), profiles
    (w / 'profiles.json').write_text(json.dumps(profiles, indent=2))
    source = legacy / 'prefix-exported.bc'; fragments = []
    for name, expected in [('collect', 6), ('collect_prefix', 3)]:
        output = w / (name + '.bc'); fragment = w / (name + '.def'); result = w / (name + '.json')
        run(name, [a.tool, 'export-literal', source, '__ebpfos_direct_varargs_' + name, name,
                   w / 'profiles.json', output, fragment, result])
        rows = json.loads(result.read_text()); assert len(rows) == expected, rows
        assert all(x['native'].startswith('__ebpfos_native_literal_words_') for x in rows)
        fragments.append(fragment); source = output
    # The production boundary planner exports the complete profile set in
    # one invocation, retaining each original's effect flags and code body.
    registry = w / 'registry.def'
    registry.write_text('NATIVE_FUNCTION(collect, collect, KF_DESTRUCTIVE)\n'
                        'NATIVE_FUNCTION(collect_prefix, collect_prefix, KF_DESTRUCTIVE | KF_SLEEPABLE)\n'
                        'NATIVE_ARG(collect_prefix, 1, "arg:max:9")\n')
    bulk = w / 'bulk.bc'; fragment = w / 'bulk.def'; report = w / 'bulk.json'
    run('bulk', [a.tool, 'export-all-literal', legacy / 'body.bc', w / 'profiles.json',
                 registry, bulk, fragment, report])
    rows = json.loads(report.read_text())['entries']
    assert len(rows) == 9 and all(x['status'] == 'selected' for x in rows), rows
    singles = [row for name in ['collect', 'collect_prefix']
               for row in json.loads((w / (name + '.json')).read_text())]
    assert {x['native'] for x in rows} == {x['native'] for x in singles}
    assert all(x['flags'] == ('KF_DESTRUCTIVE | KF_SLEEPABLE' if x['source'].startswith(
        '__ebpfos_direct_varargs_collect_prefix.') else 'KF_DESTRUCTIVE') for x in rows)
    assert fragment.read_text().count('"arg:max:9"') == 3
    # Removing the literal format cannot discard a contract on that formal.
    removed = w / 'removed-format.def'
    removed.write_text(registry.read_text() + 'NATIVE_ARG(collect, 0, "arg:nonnull")\n')
    run('removed-format-contract', [a.tool, 'export-all-literal', legacy / 'body.bc',
        w / 'profiles.json', removed, w / 'removed-format.bc',
        w / 'removed-format-fragment.def', w / 'removed-format.json'])
    refused = json.loads((w / 'removed-format.json').read_text())
    assert any(x['function'] == 'collect' and x['status'] == 'refused' and
               x['reason'] == 'original contract has no fixed formal mapping'
               for x in refused['targets'])
    assert len(refused['entries']) == 3
    full = w / 'bulk-full.def'; full.write_bytes(registry.read_bytes() + fragment.read_bytes())
    run('bulk-repeat', [a.tool, 'export-all-literal', bulk, w / 'profiles.json', full,
                       w / 'bulk-repeat.bc', w / 'bulk-repeat.def', w / 'bulk-repeat.json'])
    repeated = json.loads((w / 'bulk-repeat.json').read_text())['entries']
    assert len(repeated) == 9 and all(x['status'] == 'existing' for x in repeated), repeated
    run('bulk-unchanged', ['llvm-diff-18', bulk, w / 'bulk-repeat.bc'])
    source = bulk; fragments = [fragment]
    (w / 'native.def').write_bytes((legacy / 'native.def').read_bytes() + b''.join(p.read_bytes() for p in fragments))
    rewritten = w / 'rewritten.bc'
    assert run('rewrite', [a.tool, 'rewrite', legacy / 'units/entry.bc', w / 'native.def', rewritten]).strip() == '8'
    text = run('rewritten-ir', ['llvm-dis-18', rewritten, '-o', '-'])
    calls = [x for x in text.splitlines() if re.search(r'call .*@__ebpfos_native_(?:literal_)?words_', x)]
    assert len(calls) == 8 and all('@__ebpfos_native_literal_words_' in x for x in calls), calls
    assert run('rewrite-wide', [a.tool, 'rewrite', wide / 'entry.bc', w / 'native.def', w / 'wide.bc']).strip() == '1'
    wide_text = run('wide-ir', ['llvm-dis-18', w / 'wide.bc', '-o', '-'])
    wide_call = next(x for x in wide_text.splitlines() if 'call' in x and '@__ebpfos_native_literal_words_' in x)
    assert wide_call.count('i64 ') == 6 and 'ptr ' not in wide_call, wide_call  # result plus five inputs.
    assert run('repeat', [a.tool, 'rewrite', rewritten, w / 'native.def', w / 'repeat.bc']).strip() == '0'
    run('repeat-unchanged', ['llvm-diff-18', rewritten, w / 'repeat.bc'])
    before = run('unit-ir', ['llvm-dis-18', legacy / 'units/entry.bc', '-o', '-'])
    direct = w / 'original-spelling.ll'
    direct.write_text(before.replace('__ebpfos_direct_varargs_', ''))
    assert run('original-spelling', [a.tool, 'rewrite', direct, w / 'native.def', w / 'original-spelling.bc']).strip() == '8'
    for mode, old, new in [('named', 'unnamed_addr ', ''), ('local', 'unnamed_addr ', 'local_unnamed_addr '),
                           ('mutable', 'unnamed_addr constant ', 'global ')]:
        path = w / (mode + '.ll')
        path.write_text('\n'.join(line.replace(old, new) if line.startswith('@') else line for line in before.splitlines()))
        output = w / (mode + '.bc')
        count = int(run(mode, [a.tool, 'rewrite', path, w / 'native.def', output]).strip())
        assert count == (0 if mode == 'mutable' else 8), (mode, count)
        code = run(mode + '-ir', ['llvm-dis-18', output, '-o', '-'])
        assert not any('call' in x and '@__ebpfos_native_literal_words_' in x for x in code.splitlines())
    # A misselected alias cannot turn its hash into a proof of literal bytes,
    # callee identity or profile. The ordinary guarded binding remains usable.
    definition = (w / 'native.def').read_text()
    literal = json.loads((w / 'collect.json').read_text())[1]
    suffix = literal['native'].removeprefix('__ebpfos_native_literal_words_').split('_', 3)
    suffix[2] = base64.b32encode((literal['format'] + '!').encode()).decode().lower().rstrip('=')
    different_format = '__ebpfos_native_literal_words_' + '_'.join(suffix)
    for mode, target in [('wrong-callee', literal['native'] + '_other'),
                          ('wrong-format', different_format),
                          ('bad-name', '__ebpfos_native_literal_words_bad')]:
        if target == literal['native']:
            target = literal['native'].replace('_words_', '_words_0_', 1)
        bad = w / (mode + '.def'); bad.write_text(definition.replace(literal['native'], target))
        output = w / (mode + '.bc')
        assert int(run(mode, [a.tool, 'rewrite', legacy / 'units/entry.bc', bad, output])) == 8
        run(mode + '-verify', ['opt-18', '-passes=verify', '-disable-output', output])
        code = run(mode + '-ir', ['llvm-dis-18', output, '-o', '-'])
        calls = [line for line in code.splitlines() if 'call' in line and '@__ebpfos_native_' in line]
        assert sum('@__ebpfos_native_literal_words_' in line for line in calls) == 7, (mode, calls)
        assert sum('@__ebpfos_native_words_' in line for line in calls) == 1, (mode, calls)

    native = run('native-ir', ['llvm-dis-18', source, '-o', '-'])
    for group in ('collect', 'collect_prefix'):
        assert len(re.findall(r'DISubprogram\(name: "'+group+'"', native)) == 1
        assert 'DISubprogram(name: "__ebpfos_variadic_inline_body_'+group+'"' in native
        for row in json.loads((w / (group + '.json')).read_text()):
            body = re.search(r'^define [^\n]*@' + row['native'] + r'\([^\n]*\{\n(.*?)^}', native, re.M | re.S)
            assert body and not re.search(r'call [^\n]*@(?:collect|collect_prefix)\(', body[1]), row
            assert 'invalid-format' not in body[1], row
    linked = w / 'linked.bc'
    run('aggregate', ['llvm-extract-18', '--recursive', r'--rglob=\.str.*', '--func=entry',
                      '--func=entry_prefix', '--func=entry_wide', '--func=entry_pointer',
                      legacy / 'fixed.bc', '-o', w / 'aggregate.bc'])
    assert run('rewrite-aggregate', [a.tool, 'rewrite', w / 'aggregate.bc', w / 'native.def', w / 'aggregate-bound.bc']).strip() == '10'
    run('link', ['llvm-link-18', w / 'aggregate-bound.bc', source, '-o', linked])
    # Whole-return and shared-store comparisons against the unchanged native C.
    run('oracle', ['clang-18', '-O1', '-c', legacy / 'family.c', '-o', w / 'oracle.o'])
    symbols = run('symbols', ['llvm-nm-18', '--defined-only', '--extern-only', '--format=posix', w / 'oracle.o'])
    (w / 'renames').write_text(''.join(x.split()[0] + ' before_' + x.split()[0] + '\n' for x in symbols.splitlines()))
    run('rename', ['llvm-objcopy-18', '--redefine-syms=' + str(w / 'renames'), w / 'oracle.o'])
    (w / 'driver.c').write_text(r'''
#include <stdio.h>
typedef unsigned long long word;
extern word before_entry(word),before_entry_prefix(word),before_entry_wide(word),before_read_sink(void);
extern word entry(word),entry_prefix(word),entry_wide(word),read_sink(void);
extern word before_entry_pointer(const char *),entry_pointer(const char *);
extern void before_reset_sink(void),reset_sink(void);
int main(void){before_reset_sink();reset_sink();
 for(unsigned i=0;i<4096;i++){word x=(word)i*0x9e3779b97f4a7c15ULL;
  if(before_entry(x)!=entry(x)||before_read_sink()!=read_sink())return 1;
  if(before_entry_prefix(x)!=entry_prefix(x)||before_read_sink()!=read_sink())return 2;
  if(before_entry_wide(x)!=entry_wide(x)||before_read_sink()!=read_sink())return 3;
  char text[64];for(unsigned j=0;j<63;j++)text[j]=(char)(33+(i+j)%90);
  text[63]=0;text[i%64]=0;
  if(before_entry_pointer(text)!=entry_pointer(text)||before_read_sink()!=read_sink())return 4;
 }puts("result_store_pairs,16384\ndifferences,0");return 0;}
''')
    run('family', ['clang-18', '-O2', '-static', linked, w / 'oracle.o', w / 'driver.c', '-o', w / 'family'])
    output = run('host', [w / 'family']); assert output == 'result_store_pairs,16384\ndifferences,0\n', output
    result = dict(entries=9, projected_calls=10, host_result_store_pairs=16384, differences=0,
                  controls=16, repeat_changes=0, bulk_entries=9, KVM=False)
    (w / 'summary.json').write_text(json.dumps(result, indent=2)); print(json.dumps(result))
