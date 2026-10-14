#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One generic GP-frame family: native comparisons and refusal controls."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess
import resource


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('tool', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (args.out / (label + '.log')).write_bytes(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode()
        return result.stdout.decode()

    source = args.out / 'family.c'
    source.write_text(r'''
#include <stdarg.h>
#include <stdio.h>
typedef unsigned long long word;
static word sink;
__attribute__((noinline,used,format(printf,1,2))) word collect(const char *format, ...) {
  char buffer[256]; va_list list; va_start(list, format);
  int length=vsnprintf(buffer,sizeof(buffer),format,list); va_end(list);
  word value=(unsigned)length;
  for (const unsigned char *text=(const unsigned char *)buffer; *text; ++text) value=value*17+*text;
  sink=sink*7+value; return value;
}
void *escaped=(void *)collect;
word read_sink(void) { return sink; }
void reset_sink(void) { sink=0; }
__attribute__((noinline)) word entry(word value) {
  return collect("plain")+collect("%llu",value)+collect("%llu %llu",value,(word)(-17LL))+
         collect("%s",(const char *)"abc")+collect("%llu:%s",value,(const char *)"abcd");
}
word entry_wide(word value) { return collect("%llu%llu%llu%llu%llu",value,value,value,value,value); }
word entry_pointer(const char *text) { return collect("%s",text); }
struct context { word effects; unsigned levels; };
__attribute__((noinline,used,format(printf,3,4)))
void collect_prefix(struct context *context, int level, const char *format, ...) {
  char buffer[256]; va_list list; va_start(list, format);
  int length=vsnprintf(buffer,sizeof(buffer),format,list); va_end(list);
  word value=(unsigned)length;
  for (const unsigned char *text=(const unsigned char *)buffer; *text; ++text) value=value*17+*text;
  context->effects=context->effects*11+value;
  context->levels+=(unsigned)level; sink^=value*(unsigned)level;
}
void *escaped_prefix=(void *)collect_prefix;
__attribute__((noinline,used,format(printf,2,3)))
void collect_buffer(char *output, const char *format, ...) { output[0]=format[0]; }
__attribute__((noinline,used,noreturn,format(printf,1,2)))
void collect_noreturn(const char *format, ...) { __builtin_trap(); }
__attribute__((noinline)) word entry_prefix(word value) {
  struct context context={value,0};
  collect_prefix(&context,2,"plain");
  collect_prefix(&context,-3,"%llu",value);
  collect_prefix(&context,7,"%llu:%s",value,(const char *)"xyz");
  return context.effects+context.levels;
}
''')
    original = args.out / 'original.bc'
    run('source', ['clang-18', '-O1', '-g', '-fno-pie', '-emit-llvm', '-c', source, '-o', original])
    fixed = args.out / 'fixed.bc'
    run('packet', [args.tool, 'prepare', original, fixed])
    units = args.out / 'units'; units.mkdir(exist_ok=True)
    unit = units / 'entry.bc'
    run('unit', ['llvm-extract-18', '--recursive', r'--rglob=\.str.*', '--func=entry',
                 '--func=entry_prefix', fixed, '-o', unit])
    profiles = args.out / 'profiles.json'
    run('inventory', [args.tool, 'inventory', units, profiles])
    rows = json.loads(profiles.read_text())
    assert len(rows) == 8 and all(not row['reason'] for row in rows), rows
    assert {row['profile'] for row in rows} == {'', 'w', 'ww', 's', 'ws'}
    body = args.out / 'body.bc'
    run('native-body', ['llvm-extract-18', '--recursive', '--glob=sink', '--func=collect',
                        '--func=collect_prefix', '--func=collect_buffer', '--func=collect_noreturn',
                        '--func=read_sink', '--func=reset_sink', original, '-o', body])
    exported, fragment = args.out / 'exported.bc', args.out / 'native.def'
    entries = args.out / 'entries.json'
    run('export', [args.tool, 'export', body, '__ebpfos_direct_varargs_collect', 'collect',
                   profiles, exported, fragment, entries])
    assert len(json.loads(entries.read_text())) == 5
    prefix_exported = args.out / 'prefix-exported.bc'
    prefix_fragment = args.out / 'prefix.def'
    prefix_entries = args.out / 'prefix-entries.json'
    run('prefix-export', [args.tool, 'export', exported, '__ebpfos_direct_varargs_collect_prefix',
                         'collect_prefix', profiles, prefix_exported, prefix_fragment, prefix_entries])
    assert len(json.loads(prefix_entries.read_text())) == 3
    for function, reason in [('collect_buffer', b'char-pointer prefix requires'),
                             ('collect_noreturn', b'integer or void return')]:
        argv = [args.tool, 'export', body, '__ebpfos_direct_varargs_' + function,
                function, profiles, args.out / (function + '.bc'),
                args.out / (function + '.def'), args.out / (function + '.json')]
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (args.out / (function + '.log')).write_bytes(result.stdout + result.stderr)
        commands.append(dict(label=function, argv=list(map(str, argv)), rc=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert result.returncode != 0 and reason in result.stderr
    fragment.write_text(fragment.read_text() + prefix_fragment.read_text())
    rewritten = args.out / 'rewritten.bc'
    assert run('rewrite', [args.tool, 'rewrite', unit, fragment, rewritten]).strip() == '8'
    text = run('rewritten-ir', ['llvm-dis-18', rewritten, '-o', '-'])
    assert 'ptrtoint' not in text
    assert 'call i64 @__ebpfos_direct_varargs_collect(' not in text
    linked = args.out / 'linked.bc'
    run('link', ['llvm-link-18', rewritten, prefix_exported, '-o', linked])
    for label, bitcode in [('original', original), ('candidate', linked)]:
        obj = args.out / (label + '.o'); lib = args.out / (label + '.so')
        run(label + '-object', ['llc-18', '-relocation-model=pic', '-filetype=obj', bitcode, '-o', obj])
        run(label + '-library', ['clang-18', '-shared', obj, '-o', lib])
    libraries = [ctypes.CDLL(str(args.out / (label + '.so'))) for label in ('original', 'candidate')]
    for library in libraries:
        library.entry.argtypes = [ctypes.c_uint64]; library.entry.restype = ctypes.c_uint64
        library.entry_prefix.argtypes = [ctypes.c_uint64]; library.entry_prefix.restype = ctypes.c_uint64
        library.read_sink.restype = ctypes.c_uint64
        library.reset_sink()
    for index in range(4096):
        value = (index * 0x9e3779b97f4a7c15) & ((1 << 64) - 1)
        assert libraries[0].entry(value) == libraries[1].entry(value)
        assert libraries[0].read_sink() == libraries[1].read_sink()
        assert libraries[0].entry_prefix(value) == libraries[1].entry_prefix(value)
        assert libraries[0].read_sink() == libraries[1].read_sink()
    native_entries = json.loads(entries.read_text())
    for record in native_entries:
        guard = getattr(libraries[1], record['native'])
        guard.argtypes = [ctypes.c_char_p] + [ctypes.c_uint64 if kind == 'w' else ctypes.c_char_p for kind in record['profile']]
        guard.restype = ctypes.c_uint64
        before = libraries[1].read_sink()
        values = [1 if kind == 'w' else b'abc' for kind in record['profile']]
        assert guard(b'%n', *values) == (1 << 64) - 22
        assert libraries[1].read_sink() == before
    class Context(ctypes.Structure):
        _fields_ = [('effects', ctypes.c_uint64), ('levels', ctypes.c_uint)]
    for record in json.loads(prefix_entries.read_text()):
        guard = getattr(libraries[1], record['native'])
        guard.argtypes = [ctypes.POINTER(Context), ctypes.c_int, ctypes.c_char_p] + [
            ctypes.c_uint64 if kind == 'w' else ctypes.c_char_p for kind in record['profile']]
        guard.restype = None
        context = Context(23, 11); before = libraries[1].read_sink()
        values = [1 if kind == 'w' else b'abc' for kind in record['profile']]
        guard(ctypes.byref(context), 7, b'%n', *values)
        assert (context.effects, context.levels) == (23, 11)
        assert libraries[1].read_sink() == before
    # Refusals mutate the same family, rather than adding Linux closure fixtures.
    controls = 2
    unit_text = run('unit-ir', ['llvm-dis-18', unit, '-o', '-'])
    for label, old, new in [('gp-offset', 'store i32 8,', 'store i32 16,'),
                          ('volatile', 'store i32 8,', 'store volatile i32 8,'),
                          ('address-space', 'p:64:64', 'p:32:32')]:
        if old not in unit_text:
            if label == 'address-space':
                old = unit_text.split('target datalayout = "', 1)[1].split('"', 1)[0]
                new = 'E-p:32:32'
            else:
                raise AssertionError(label)
        path = units / (label + '.ll'); path.write_text(unit_text.replace(old, new))
        bad = units / (label + '.bc'); run(label + '-assemble', ['llvm-as-18', path, '-o', bad])
        output = args.out / (label + '.json')
        run(label + '-inventory', [args.tool, 'inventory', units, output])
        bad_rows = json.loads(output.read_text())
        assert all(row['reason'] for row in bad_rows if row['unit'] == label + '.bc' and
                   row['callee'] == '__ebpfos_direct_varargs_collect'), label
        bad.unlink(); controls += 1
    unsupported = args.out / 'unsupported'; unsupported.mkdir(exist_ok=True)
    for function in ['entry_wide', 'entry_pointer']:
        run(function + '-unit', ['llvm-extract-18', '--recursive', r'--rglob=\.str.*',
                                '--func=' + function, fixed, '-o', unsupported / (function + '.bc')])
    refusal_rows = args.out / 'unsupported.json'
    run('unsupported-inventory', [args.tool, 'inventory', unsupported, refusal_rows])
    assert all(row['reason'] for row in json.loads(refusal_rows.read_text()))
    controls += 2
    empty = args.out / 'empty.def' ; empty.write_text('')
    unchanged = args.out / 'unchanged.bc'
    assert run('no-binding', [args.tool, 'rewrite', unit, empty, unchanged]).strip() == '0'
    controls += 1
    result = dict(profiles=8, host_comparisons=8192, return_and_store_differences=0,
                  refusal_controls=controls, mismatch_controls=8, KVM=False)
    (args.out / 'result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
