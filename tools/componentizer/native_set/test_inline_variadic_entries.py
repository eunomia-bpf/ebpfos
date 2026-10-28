from tests.compiler.run_case import helper_command
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One native variadic-entry family, including guards and shared effects."""
import argparse
import ctypes
import json
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('tool', 'word-tool', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args(); w = a.out.resolve(); w.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv)); r = subprocess.run(helper_command(argv), capture_output=True)
        (w / (label + '.log')).write_bytes(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (w / 'commands.json').write_text(json.dumps(commands, indent=2))
        r.check_returncode(); return r.stdout.decode()

    fixture = w / 'family'
    run('word-controls', ['python3', Path(__file__).with_name('test_variadic_word_entries.py'),
                          '--tool', a.word_tool, '--out', fixture])
    original = fixture / 'linked.bc'; direct = w / 'direct.bc'
    result = json.loads(run('inline', [a.tool, original, fixture / 'native.def', direct]))
    # Current exports already use the same body refresh. An older word tool
    # exercises all eight legacy forwarders through the standalone refresher.
    assert result['changed'] in (0, 8), result
    repeat = json.loads(run('repeat', [a.tool, direct, fixture / 'native.def', w / 'repeat.bc']))
    assert repeat['changed'] == 0, repeat
    run('repeat-code', ['llvm-diff-18', direct, w / 'repeat.bc'])
    for name in ('collect', 'collect_prefix', 'read_sink', 'reset_sink', 'entry', 'entry_prefix'):
        run('unchanged-' + name, ['llvm-diff-18', original, direct, name])

    # Refuse unsupported transfers/bodies and leave unrelated native list
    # consumers untouched. These are controls of this same ABI family.
    prefix = 'target triple = "x86_64-unknown-linux-gnu"\ntarget datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"\n'
    negatives = {
        'recursive': 'define dso_local i64 @f(i64 %v, ...) { %n = call i64 (i64, ...) @f(i64 %v)\nret i64 %n }',
        'floating': 'define dso_local i64 @f(i64 %v, ...) { %x = va_arg ptr null, double\n%y = fptoui double %x to i64\nret i64 %y }',
        'missing-body': 'declare i64 @f(i64, ...)',
        'naked': 'define dso_local i64 @f(i64 %v, ...) naked { ret i64 %v }',
        'interposed': 'define i64 @f(i64 %v, ...) { ret i64 %v }',
    }
    for label, body in negatives.items():
        path = w / (label + '.ll')
        path.write_text(prefix + body + '\ndefine i64 @__ebpfos_native_words_control(i64 %v) {\n'
                        '%r = call i64 (i64, ...) @f(i64 %v, i64 1)\nret i64 %r\n}\n')
        definition = w / (label + '.def')
        definition.write_text('NATIVE_FUNCTION(control, __ebpfos_native_words_control, 0)\n')
        output = w / (label + '.bc')
        report = json.loads(run(label, [a.tool, path, definition, output]))
        assert report['changed'] == 0, (label, report)
        run(label + '-unchanged', ['llvm-diff-18', path, output])

    (w / 'scoped.ll').write_text(prefix + r'''
declare void @llvm.va_copy(ptr, ptr)
declare void @llvm.va_end(ptr)
define void @unrelated(ptr %out, ptr %in) {
 call void @llvm.va_copy(ptr %out, ptr %in)
 call void @llvm.va_end(ptr %out)
 ret void
}
define dso_local i64 @f(i64 %v, ...) { ret i64 %v }
define i64 @__ebpfos_native_words_control(i64 %v) {
 %r = call i64 (i64, ...) @f(i64 %v, i64 1)
 ret i64 %r
}
''')
    report = json.loads(run('scoped', [a.tool, w / 'scoped.ll', w / 'recursive.def', w / 'scoped.bc']))
    assert report['changed'] == 1, report
    run('unrelated-list-unchanged', ['llvm-diff-18', w / 'scoped.ll', w / 'scoped.bc', 'unrelated', 'f'])

    for label, bitcode in [('before', original), ('after', direct)]:
        run(label + '-object', ['llc-18', '-relocation-model=pic', '-filetype=obj', bitcode,
                               '-o', w / (label + '.o')])
        run(label + '-library', ['clang-18', '-shared', w / (label + '.o'),
                                '-o', w / (label + '.so')])
    libraries = [ctypes.CDLL(str(w / (label + '.so'))) for label in ('before', 'after')]
    for lib in libraries:
        for name in ('entry', 'entry_prefix'):
            f = getattr(lib, name); f.argtypes = [ctypes.c_uint64]; f.restype = ctypes.c_uint64
        lib.read_sink.restype = ctypes.c_uint64
        lib.reset_sink()
    for i in range(4096):
        value = (i * 0x9e3779b97f4a7c15) & ((1 << 64) - 1)
        for name in ('entry', 'entry_prefix'):
            assert getattr(libraries[0], name)(value) == getattr(libraries[1], name)(value)
            assert libraries[0].read_sink() == libraries[1].read_sink()
    class Context(ctypes.Structure):
        _fields_ = [('effects', ctypes.c_uint64), ('levels', ctypes.c_uint)]
    for kind in ('entries', 'prefix-entries'):
        for row in json.loads((fixture / (kind + '.json')).read_text()):
            values = [1 if c == 'w' else b'abc' for c in row['profile']]
            for lib in libraries:
                call = getattr(lib, row['native']); prefix = kind == 'prefix-entries'
                call.argtypes = ([ctypes.POINTER(Context), ctypes.c_int] if prefix else []) + [ctypes.c_char_p] + [
                    ctypes.c_uint64 if c == 'w' else ctypes.c_char_p for c in row['profile']]
                call.restype = None if prefix else ctypes.c_uint64
                context = Context(23, 11); before = lib.read_sink()
                value = call(*([ctypes.byref(context), 7] if prefix else []), b'%n', *values)
                assert lib.read_sink() == before and (context.effects, context.levels) == (23, 11)
                if not prefix: assert value == (1 << 64) - 22

    # The static executable compares the unchanged native C oracle and the
    # refreshed entries in one process. Prefix definitions, never libc imports.
    run('oracle', ['clang-18', '-O1', '-g', '-c', fixture / 'family.c', '-o', w / 'oracle.o'])
    symbols = run('oracle-symbols', ['llvm-nm-18', '--defined-only', '--extern-only',
                                    '--format=posix', w / 'oracle.o'])
    (w / 'renames').write_text(''.join(line.split()[0] + ' before_' + line.split()[0] + '\n'
                                     for line in symbols.splitlines()))
    run('rename-oracle', ['llvm-objcopy-18', '--redefine-syms=' + str(w / 'renames'), w / 'oracle.o'])
    guards = ['typedef unsigned long long word;\nstruct context {word effects; unsigned levels;};\nextern word read_sink(void);\n']
    cases = []
    for kind in ('entries', 'prefix-entries'):
        for row in json.loads((fixture / (kind + '.json')).read_text()):
            prefix = kind == 'prefix-entries'
            params = (['struct context *', 'int'] if prefix else []) + ['const char *'] + [
                'word' if c == 'w' else 'const char *' for c in row['profile']]
            guards.append('extern ' + ('void' if prefix else 'word') + ' ' + row['native'] + '(' + ','.join(params) + ');\n')
            for fmt in ('%n', '', 'different'):
                args = (['&context', '7'] if prefix else []) + [json.dumps(fmt)] + [
                    '1' if c == 'w' else '"abc"' for c in row['profile']]
                call = row['native'] + '(' + ','.join(args) + ')'
                cases.append('{struct context context={23,11};word before=read_sink();' +
                             (call + ';' if prefix else 'if(' + call + '!=(word)-22)return 1;') +
                             'if(read_sink()!=before||context.effects!=23||context.levels!=11)return 2;}\n')
    guards.append('int check_guards(void){' + ''.join(cases) + 'return 0;}\n')
    (w / 'guards.c').write_text(''.join(guards))
    (w / 'driver.c').write_text(r'''
#include <stdio.h>
typedef unsigned long long word;
extern word before_entry(word), before_entry_prefix(word), before_read_sink(void);
extern word entry(word), entry_prefix(word), read_sink(void);
extern void before_reset_sink(void), reset_sink(void);
extern int check_guards(void);
int main(void) {
 before_reset_sink(); reset_sink();
 for(unsigned i=0;i<4096;i++) {
  word v=(word)i*0x9e3779b97f4a7c15ULL;
  if(before_entry(v)!=entry(v)||before_read_sink()!=read_sink())return 1;
  if(before_entry_prefix(v)!=entry_prefix(v)||before_read_sink()!=read_sink())return 2;
 }
 if(check_guards())return 3;
 puts("result_store_pairs,8192\nguard_controls,24\ndifferences,0");return 0;
}
''')
    run('static-family', ['clang-18', '-O2', '-static', w / 'oracle.o', direct, w / 'driver.c', w / 'guards.c',
                          '-o', w / 'family-executable'])
    output = run('host-family', [w / 'family-executable'])
    assert output == 'result_store_pairs,8192\nguard_controls,24\ndifferences,0\n', output
    summary = dict(entries=8, host_result_store_pairs=8192, guard_controls=16, refusal_controls=5,
                   static_guard_controls=24, differences=0, unchanged_functions=6, repeat_changes=0, KVM=False)
    (w / 'summary.json').write_text(json.dumps(summary, indent=2)); print(json.dumps(summary))
