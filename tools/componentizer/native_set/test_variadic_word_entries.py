#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One generic GP-frame family: native comparisons and refusal controls."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess
import resource
import re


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
__attribute__((noinline,used,format(printf,3,4)))
int collect_sized(char *output, word size, const char *format, ...) {
  va_list list; va_start(list, format);
  int result=vsnprintf(output,size,format,list); va_end(list); return result;
}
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
                        '--func=collect_prefix', '--func=collect_buffer', '--func=collect_sized', '--func=collect_noreturn',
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
    unsupported_rows = json.loads(refusal_rows.read_text())
    assert all(row['reason'] for row in unsupported_rows if row['caller'] == 'entry_wide')
    pointer_rows = [row for row in unsupported_rows if row['caller'] == 'entry_pointer']
    assert len(pointer_rows) == 1 and not pointer_rows[0]['reason']
    assert pointer_rows[0]['profile'] == 's' and pointer_rows[0]['dynamic_strings'] == 1
    controls += 2
    empty = args.out / 'empty.def' ; empty.write_text('')
    unchanged = args.out / 'unchanged.bc'
    assert run('no-binding', [args.tool, 'rewrite', unit, empty, unchanged]).strip() == '0'
    controls += 1
    # Open-boundary extraction keeps ordinary C variadic calls instead of a
    # prepared GP frame. The same existing exports must accept that shape.
    direct_source = args.out / 'direct.c'
    direct_source.write_text(source.read_text() + r'''
word entry_promoted(word value) {
  return collect("%d:%u",(int)value,(unsigned)value)+collect("%*.*d",7,3,(int)value);
}
word dynamic_format(const char *format,word value) { return collect(format,value); }
word dynamic_text(const char *text) { return collect("%s",text); }
word pointer_format(const void *pointer) { return collect("%p",pointer); }
word floating(double value) { return collect("%f",value); }
''')
    direct_original = args.out / 'direct-original.bc'
    run('direct-source', ['clang-18', '-O1', '-g', '-fno-pie', '-emit-llvm', '-c', direct_source, '-o', direct_original])
    direct_units = args.out / 'direct-units'; direct_units.mkdir(exist_ok=True)
    direct_unit = direct_units / 'entries.bc'
    run('direct-unit', ['llvm-extract-18', '--recursive', r'--rglob=\.str.*',
                       '--func=entry', '--func=entry_prefix', '--func=entry_promoted', direct_original, '-o', direct_unit])
    direct_profiles = args.out / 'direct-profiles.json'
    run('direct-inventory', [args.tool, 'inventory', direct_units, direct_profiles])
    assert len(json.loads(direct_profiles.read_text())) == 10
    assert all(not row['reason'] for row in json.loads(direct_profiles.read_text()))
    direct_exported = args.out / 'direct-exported.bc'; direct_def = args.out / 'direct.def'
    run('direct-export', [args.tool, 'export', body, '__ebpfos_direct_varargs_collect', 'collect',
                         direct_profiles, direct_exported, direct_def, args.out / 'direct-entries.json'])
    direct_prefix = args.out / 'direct-prefix.bc'; direct_prefix_def = args.out / 'direct-prefix.def'
    run('direct-prefix-export', [args.tool, 'export', direct_exported, '__ebpfos_direct_varargs_collect_prefix',
                                'collect_prefix', direct_profiles, direct_prefix, direct_prefix_def,
                                args.out / 'direct-prefix-entries.json'])
    direct_def.write_text(direct_def.read_text() + direct_prefix_def.read_text())
    direct_rewritten = args.out / 'direct-rewritten.bc'
    assert run('direct-rewrite', [args.tool, 'rewrite', direct_unit, direct_def, direct_rewritten]).strip() == '10'
    direct_text = run('direct-ir', ['llvm-dis-18', direct_rewritten, '-o', '-'])
    assert 'ptrtoint' not in direct_text and 'zext i32' in direct_text
    assert 'declare i64 @collect(' not in direct_text
    assert run('direct-idempotence', [args.tool, 'rewrite', direct_rewritten, direct_def,
                                     args.out / 'direct-twice.bc']).strip() == '0'
    assert run('direct-no-binding', [args.tool, 'rewrite', direct_unit, empty,
                                    args.out / 'direct-unbound.bc']).strip() == '0'
    direct_linked = args.out / 'direct-linked.bc'
    direct_callers = args.out / 'direct-callers.bc'
    run('direct-callers', ['llvm-extract-18', r'--rglob=\.str.*', '--func=entry',
                          '--func=entry_prefix', '--func=entry_promoted', direct_rewritten, '-o', direct_callers])
    run('direct-link', ['llvm-link-18', direct_callers, direct_prefix, '-o', direct_linked])
    # Build two separate executables too, so this one ABI family can be run
    # in KVM without replacing its differential with a host-only ctypes call.
    driver = args.out / 'direct-driver.c'
    driver.write_text(r'''
#include <stdio.h>
typedef unsigned long long word;
word entry(word),entry_prefix(word),entry_promoted(word),read_sink(void);
int main(void) {
  for(unsigned i=0;i<4096;++i) {
    word value=(word)i*0x9e3779b97f4a7c15ULL;
    word a=entry(value),sa=read_sink(),b=entry_prefix(value),sb=read_sink();
    word c=entry_promoted(value),sc=read_sink();
    printf("%u %llu %llu %llu %llu %llu %llu\n",i,a,sa,b,sb,c,sc);
  }
  return 0;
}
''')
    declarations, checks = [], []
    for record in json.loads((args.out / 'direct-entries.json').read_text()):
        tail = ','.join('word' if kind == 'w' else 'const char *' for kind in record['profile'])
        declarations.append('extern word ' + record['native'] + '(const char *' + (',' + tail if tail else '') + ');')
        values = ','.join('1' if kind == 'w' else '"abc"' for kind in record['profile'])
        checks.append('if (' + record['native'] + '("%n"' + (',' + values if values else '') + ')!=(word)-22 || read_sink()!=saved) return 8;')
    declarations.append('struct context { word effects; unsigned levels; };')
    for record in json.loads((args.out / 'direct-prefix-entries.json').read_text()):
        tail = ','.join('word' if kind == 'w' else 'const char *' for kind in record['profile'])
        declarations.append('extern void ' + record['native'] + '(struct context *,int,const char *' + (',' + tail if tail else '') + ');')
        values = ','.join('1' if kind == 'w' else '"abc"' for kind in record['profile'])
        checks.append(record['native'] + '(&context,7,"%n"' + (',' + values if values else '') + '); if (context.effects!=23 || context.levels!=11 || read_sink()!=saved) return 9;')
    driver.write_text(driver.read_text().replace('int main(void)', '#ifdef CANDIDATE_CONTROL\n' +
        '\n'.join(declarations) + '\n#endif\nint main(void)').replace('  return 0;',
        '#ifdef CANDIDATE_CONTROL\n word saved=read_sink(); struct context context={23,11};\n' +
        '\n'.join(checks) + '\n fprintf(stderr,"GUARDS=%u FAILURES=0\\n",' + str(len(checks)) + ');\n#endif\n  return 0;'))
    direct_outputs = []
    for label, bitcode in [('direct-original', direct_original), ('direct-candidate', direct_linked)]:
        obj = args.out / (label + '.o')
        run(label + '-object', ['llc-18', '-filetype=obj', bitcode, '-o', obj])
        run(label + '-executable', ['clang-18', '-no-pie', '-static',
                                   *(['-DCANDIDATE_CONTROL'] if label == 'direct-candidate' else []),
                                   driver, obj, '-o', args.out / label])
        direct_outputs.append(run(label + '-host-diagnostic', [args.out / label]))
    assert direct_outputs[0] == direct_outputs[1]
    refused = args.out / 'direct-refused.bc'
    run('direct-negative-unit', ['llvm-extract-18', r'--rglob=\.str.*',
         '--func=collect', '--func=dynamic_format', '--func=dynamic_text', '--func=pointer_format', '--func=floating',
         direct_original, '-o', refused])
    assert run('direct-negative-rewrite', [args.tool, 'rewrite', refused, direct_def,
                                         args.out / 'direct-negative-after.bc']).strip() == '1'
    # Dynamic text now reaches its registered textN__str boundary. Dynamic
    # formats, %p and FP still have no supported outgoing interface.
    after = run('direct-negative-ir', ['llvm-dis-18', args.out / 'direct-negative-after.bc', '-o', '-'])
    assert 'define ' in after and 'ptrtoint' not in after
    for name in ['dynamic_format', 'dynamic_text', 'pointer_format', 'floating']:
        function_body = after.split('@'+name+'(', 1)[1].split('\n}', 1)[0]
        assert ('@__ebpfos_native_words_' in function_body) == (name == 'dynamic_text'), name
    native_ir = run('direct-export-ir', ['llvm-dis-18', direct_prefix, '-o', '-'])
    assert 'text1__str' in native_ir
    controls += 6
    # The batch exporter handles the whole profile set in one native module,
    # preserving each original's flags and fixed-formal contracts.
    bulk_registry = args.out / 'bulk-registry.def'
    bulk_registry.write_text('NATIVE_FUNCTION(collect, collect, KF_SLEEPABLE | KF_DESTRUCTIVE)\n'
        'NATIVE_FUNCTION(collect_prefix, collect_prefix, KF_DESTRUCTIVE)\n'
        'NATIVE_ARG(collect_prefix, 1, "arg:max:9")\n')
    bulk = args.out / 'bulk.bc'; bulk_def = args.out / 'bulk.def'; bulk_report = args.out / 'bulk.json'
    run('bulk-export', [args.tool, 'export-all', body, direct_profiles, bulk_registry, bulk, bulk_def, bulk_report])
    bulk_rows = json.loads(bulk_report.read_text())['entries']
    assert len(bulk_rows) == 10 and all(x['status'] == 'selected' for x in bulk_rows)
    assert sum(x['flags'] == 'KF_SLEEPABLE | KF_DESTRUCTIVE' for x in bulk_rows) == 7
    assert sum(x['flags'] == 'KF_DESTRUCTIVE' for x in bulk_rows) == 3
    assert sum('arg:max:9' in line for line in bulk_def.read_text().splitlines()) == 3
    bulk_registry.write_text(bulk_registry.read_text() + bulk_def.read_text())
    run('bulk-repeat', [args.tool, 'export-all', bulk, direct_profiles, bulk_registry,
         args.out / 'bulk-repeat.bc', args.out / 'bulk-repeat.def', args.out / 'bulk-repeat.json'])
    repeated = json.loads((args.out / 'bulk-repeat.json').read_text())['entries']
    assert len(repeated) == 10 and all(x['status'] == 'existing' for x in repeated)
    assert not (args.out / 'bulk-repeat.def').read_text()
    run('bulk-unchanged', ['llvm-diff-18', bulk, args.out / 'bulk-repeat.bc'])
    for name in ['collect', 'collect_prefix', 'read_sink', 'reset_sink']:
        run('bulk-original-' + name, ['llvm-diff-18', body, bulk, name])
    run('bulk-unregistered', [args.tool, 'export-all', body, direct_profiles, empty,
         args.out / 'bulk-unregistered.bc', args.out / 'bulk-unregistered.def', args.out / 'bulk-unregistered.json'])
    refused_rows = json.loads((args.out / 'bulk-unregistered.json').read_text())
    assert not refused_rows['entries'] and len(refused_rows['targets']) == 2
    assert all(x['reason'] == 'original has no registered native effect contract' for x in refused_rows['targets'])
    assert not (args.out / 'bulk-unregistered.def').read_text()
    run('bulk-refused-unchanged', ['llvm-diff-18', body, args.out / 'bulk-unregistered.bc'])
    bulk_linked = args.out / 'bulk-linked.bc'
    run('bulk-link', ['llvm-link-18', direct_callers, bulk, '-o', bulk_linked])
    run('bulk-object', ['llc-18', '-filetype=obj', bulk_linked, '-o', args.out / 'bulk.o'])
    run('bulk-executable', ['clang-18', '-no-pie', '-static', '-DCANDIDATE_CONTROL', driver,
                           args.out / 'bulk.o', '-o', args.out / 'bulk-candidate'])
    assert run('bulk-host-diagnostic', [args.out / 'bulk-candidate']) == direct_outputs[0]
    controls += 5
    sized_profiles=args.out/'sized-profiles.json'
    sized_profiles.write_text(json.dumps([dict(callee='collect_sized',fixed=3,
        profile='w',format='[%llu]',reason='')]))
    for label,contract,accept in [
        ('valid','NATIVE_ARG(collect_sized, 0, "arg:sz:1")\n',True),
        ('missing','',False),
        ('format','NATIVE_ARG(collect_sized, 0, "arg:sz:2")\n',False),
        ('self','NATIVE_ARG(collect_sized, 0, "arg:sz:0")\n',False),
        ('large','NATIVE_ARG(collect_sized, 0, "arg:sz:4294967295")\n',False),
        ('duplicate','NATIVE_ARG(collect_sized, 0, "arg:sz:1")\n'*2,False)]:
        definition=args.out/('sized-'+label+'.def')
        definition.write_text('NATIVE_FUNCTION(collect_sized, collect_sized, KF_DESTRUCTIVE)\n'+contract+
            'NATIVE_ARG(collect_sized, 0, "arg:nullable")\n'
            'NATIVE_ARG(collect_sized, 0, "arg:nonnull-size")\n')
        target=args.out/('sized-'+label+'.bc');fragment=args.out/('sized-'+label+'-fragment.def')
        report=args.out/('sized-'+label+'.json')
        run('sized-'+label,[args.tool,'export-all-literal',body,sized_profiles,
            definition,target,fragment,report])
        rows=json.loads(report.read_text());assert bool(rows['entries'])==accept,rows
        if accept:
            entry=rows['entries'][0]['native']
            assert 'NATIVE_ARG('+entry+', 0, "arg:sz:1")'in fragment.read_text()
            assert 'NATIVE_ARG('+entry+', 0, "arg:nullable")'in fragment.read_text()
            assert 'NATIVE_ARG('+entry+', 0, "arg:nonnull-size")'in fragment.read_text()
            run('sized-original-body',['llvm-diff-18',body,target,'collect_sized'])
        else:
            assert rows['targets'][0]['status']=='refused',rows
            assert not fragment.read_text()
    controls += 6
    choice_source=args.out/'choice.c'
    choice_source.write_text(r"""
typedef unsigned long long word;
extern word collect(const char *, ...);
word entry_choice(word x) { const char *f=(x&1)?"%llu":"%llx"; return collect(f,x); }
word entry_unknown(const char *f,word x) { return collect((x&1)?f:"%llx",x); }
word entry_bad(word x) { return collect((x&1)?"%llu":"%s",x); }
""")
    choice=args.out/'choice.bc';choice_profiles=args.out/'choice-profiles.json'
    run('choice-source',['clang-18','-O1','-g','-fno-pie','-emit-llvm','-c',choice_source,'-o',choice])
    run('choice-inventory',[args.tool,'inventory-module',choice,choice_profiles])
    choices=json.loads(choice_profiles.read_text())
    assert len([r for r in choices if r.get('finite_format_choice')])==2,choices
    assert not any(r.get('finite_format_choice')for r in choices if r['caller']!='entry_choice')
    choice_body=args.out/'choice-body.bc';choice_def=args.out/'choice.def';choice_report=args.out/'choice.json'
    run('choice-export',[args.tool,'export-all-literal',body,choice_profiles,bulk_registry,
        choice_body,choice_def,choice_report])
    choice_registry=args.out/'choice-registry.def';choice_registry.write_text(choice_def.read_text())
    rewritten_choice=args.out/'choice-rewritten.bc'
    assert run('choice-rewrite',[args.tool,'rewrite',choice,choice_registry,rewritten_choice]).strip()=='1'
    text=run('choice-dis',['llvm-dis-18',rewritten_choice,'-o','-'])
    assert 'format.true:'in text and 'format.false:'in text
    without_promise=args.out/'choice-no-promise.ll';without_promise.write_text(
        run('choice-original-dis',['llvm-dis-18',choice,'-o','-']).replace('noundef',''))
    assert run('choice-no-promise',[args.tool,'rewrite',without_promise,choice_registry,
        args.out/'choice-no-promise.bc']).strip()=='0'
    partial=args.out/'choice-partial.def';lines=choice_def.read_text().splitlines()
    partial.write_text('\n'.join(lines[:1])+'\n')
    assert run('choice-partial',[args.tool,'rewrite',choice,partial,args.out/'choice-partial.bc']).strip()=='0'
    poisoned=args.out/'choice-poison.ll'
    poisoned.write_text(re.sub(r'select i1 [^,]+,','select i1 poison,',
        run('choice-poison-source',['llvm-dis-18',choice,'-o','-']),count=1))
    assert run('choice-poison',[args.tool,'rewrite',poisoned,choice_registry,
        args.out/'choice-poison.bc']).strip()=='0'
    gp_choice=args.out/'choice-gp.bc';gp_rewritten=args.out/'choice-gp-rewritten.bc'
    run('choice-gp-prepare',[args.tool,'prepare',choice,gp_choice])
    assert run('choice-gp-rewrite',[args.tool,'rewrite',gp_choice,choice_registry,gp_rewritten]).strip()=='1'
    choice_driver=args.out/'choice-driver.c';choice_driver.write_text(r"""
#include <stdio.h>
typedef unsigned long long word;
word entry_choice(word),read_sink(void);
int main(void) {for(unsigned i=0;i<4096;i++){word x=(word)i*0x9e3779b97f4a7c15ULL;
 word result=entry_choice(x),state=read_sink();
 printf("%u %llu %llu\n",i,result,state);}return 0;}
""")
    outputs=[]
    for label,caller,provider in [('original',choice,body),('candidate',rewritten_choice,choice_body),
                                  ('gp-candidate',gp_rewritten,choice_body)]:
        joined=args.out/('choice-'+label+'.bc');exe=args.out/('choice-'+label)
        selected=args.out/('choice-'+label+'-caller.bc')
        run('choice-select-'+label,['llvm-extract-18',r'--rglob=\.str.*','--func=entry_choice',caller,'-o',selected])
        run('choice-link-'+label,['llvm-link-18',selected,provider,'-o',joined])
        run('choice-exe-'+label,['clang-18','-O2','-no-pie','-static',choice_driver,joined,'-o',exe])
        outputs.append(run('choice-run-'+label,[exe]))
    assert outputs[0]==outputs[1]==outputs[2]
    controls += 6
    result = dict(profiles=8, host_comparisons=8192, return_and_store_differences=0,
                  direct_sites=10, direct_host_comparisons=12288,
                  bulk_sites=10, bulk_repeat_changes=0, bulk_original_bodies_equal=True,
                  refusal_controls=controls, mismatch_controls=8,
                  sized_prefix_exports=1,sized_prefix_refusals=5,finite_format_comparisons=8192,KVM=False)
    (args.out / 'result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
