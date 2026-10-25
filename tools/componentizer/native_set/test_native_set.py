#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host controls for declared imports, ABI refusals and actual BTF emission."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types


def run(*args, env=None, good=True):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, env=env)
    assert (result.returncode == 0) == good, result.stdout + result.stderr
    return result


NATIVE = r'''
struct item { long value; struct item *next; };
enum choice { FIRST, LAST, CHOICE_COUNT };
__attribute__((btf_decl_tag("bpf_kfunc")))
long native_read(const struct item *p __attribute__((btf_decl_tag("arg:untrusted"))),
                 enum choice n __attribute__((btf_decl_tag("arg:max:1")))) { return p->value + n; }
enum ebpfos_native_scalar_counts { __native_count_native_bool_0 = 4 };
static enum ebpfos_native_scalar_counts __attribute__((used)) native_count_btf;
__attribute__((btf_decl_tag("bpf_kfunc")))
_Bool native_bool(unsigned n __attribute__((btf_decl_tag("arg:max:3")))) { return n != 0; }
__attribute__((btf_decl_tag("bpf_kfunc")))
volatile unsigned long *native_single_result(volatile unsigned long *p, unsigned n) { return p; }
__attribute__((btf_decl_tag("bpf_kfunc")))
long native_user(const void __attribute__((btf_type_tag("user"))) *p __attribute__((btf_decl_tag("arg:address")))) { return (long)p; }
long native_pair(const void __attribute__((btf_type_tag("user"))) *p __attribute__((btf_decl_tag("arg:address"))),
                 const void __attribute__((btf_type_tag("user"))) *other) { return (long)p + (long)other; }
'''

SOURCE = r'''
struct item { long value; struct item *next; };
enum choice { FIRST, LAST, CHOICE_COUNT };
extern long source_step(long);
__attribute__((noinline)) long native_read(const struct item *p, enum choice n) {
  return source_step(p->value) + n;
}
__attribute__((noinline)) long source_alias(const struct item *p, enum choice n) {
  return source_step(p->value) + n;
}
__attribute__((noinline)) _Bool native_bool(unsigned n) { return n != 0; }
__attribute__((noinline)) long native_user(const void *p) { return (long)p; }
long unrelated(long n) { return source_step(n); }
long caller(const struct item *p, enum choice n) {
  return native_read(p, n) + source_alias(p, n) + native_bool(n) + native_user(p);
}
'''

LIST = '''/* one shared grammar, 0-based BTF component indexes */
NATIVE_FUNCTION(native_read, native_read, KF_TRUSTED_ARGS)
NATIVE_ARG(native_read, 0, "arg:untrusted")
NATIVE_ENUM_MAX(native_read, 1, choice, CHOICE_COUNT)
NATIVE_ALIAS(source_alias, native_read)
NATIVE_FUNCTION(native_bool, native_bool, 0)
NATIVE_COUNT_MAX(native_bool, 0, CONTROL_COUNT)
NATIVE_FUNCTION(native_user, native_user, 0)
NATIVE_ARG(native_user, 0, "arg:address")
NATIVE_POINTEE_TAG(native_user, 0, "user")
NATIVE_FUNCTION(native_pair, native_pair, 0)
NATIVE_ARG(native_pair, 0, "arg:address")
'''


def forwarded_address_controls(work, plugin, env):
    source = r'''
typedef const void __attribute__((btf_type_tag("user"))) *user_address;
struct detail { long value; };
extern long native_user(user_address);
extern long native_pair(user_address, user_address);
extern long observer(user_address);
const void *escaped;
long forward(user_address p) { return native_user(p); }
long forward_record(const struct detail __attribute__((btf_type_tag("user"))) *p) { return native_user(p); }
long multiple(user_address p) { return native_user(p) + native_user(p); }
long unused(user_address p) { return 0; }
long load(user_address p) { return *(const volatile long *)p + native_user(p); }
long store(user_address p) { *(volatile long *)p = 1; return native_user(p); }
long escape(user_address p) { escaped = p; return native_user(p); }
user_address returned(user_address p) { native_user(p); return p; }
long arithmetic(user_address p, long n) { return native_user((const char *)p + n); }
long aggregate(user_address p, user_address other, int condition) { return native_user(condition ? p : other); }
long integer(user_address p) { return (long)p + native_user(p); }
long unknown(user_address p) { return observer(p); }
long mixed(user_address p) { return observer(p) + native_user(p); }
long uncontracted_slot(user_address p) { return native_pair(0, p); }
long repeated_slot(user_address p) { return native_pair(p, p); }
long ordinary(const void *p) { return native_user(p); }
long qualified(const void __attribute__((btf_type_tag("user"),btf_type_tag("percpu"))) *p) { return native_user(p); }
long existing_contract(user_address p __attribute__((btf_decl_tag("arg:nonnull")))) { return native_user(p); }
'''
    (work / 'forwarded.c').write_text(source)
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'forwarded.c', '-o', work / 'forwarded.bc')
    before = run('llvm-dis', work / 'forwarded.bc', '-o', '-').stdout
    result = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'forwarded.bc',
                 '-o', work / 'forwarded-import.bc', env=env)
    assert '"forwarded_user_addresses":3' in result.stdout, result.stdout
    after = run('llvm-dis', work / 'forwarded-import.bc', '-o', '-').stdout
    # Only parameter annotation nodes change. Every body and source signature survives.
    for match in re.finditer(r'^define ([^\n]*)\{\n(.*?)^}', before, re.M | re.S):
        name = re.search(r'@([^(]+)\(', match[1])[1]
        revised = re.search(r'^define ([^\n]*@' + name + r'\([^\n]*)\{\n(.*?)^}', after, re.M | re.S)
        assert revised, name
        for original, new in zip(match.groups(), revised.groups()):
            new = re.sub(r', !ebpfos\.native\.entry !\d+', '', new)
            original_attributes = dict(re.findall(r'^attributes #(\d+) = (.*)$', before, re.M))
            new_attributes = dict(re.findall(r'^attributes #(\d+) = (.*)$', after, re.M))
            original = re.sub(r'#(\d+)', lambda group: original_attributes[group[1]], original)
            new = re.sub(r'#(\d+)', lambda group: new_attributes[group[1]], new)
            assert re.sub(r'!\d+', '!slot', original) == re.sub(r'!\d+', '!slot', new), name
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'forwarded-import.bc',
        '-o', work / 'forwarded-import.o')
    emitted = btf_types(work / 'forwarded-import.o')
    positive = {'forward', 'forward_record', 'multiple'}
    negative = {'unused', 'load', 'store', 'escape', 'returned', 'arithmetic', 'aggregate', 'integer',
                'unknown', 'mixed', 'uncontracted_slot', 'repeated_slot', 'ordinary', 'qualified', 'existing_contract'}
    for name in positive | negative:
        ident, function = next((i, t) for i, t in emitted.items() if t['kind'] == 12 and t['name'] == name)
        tags = {(t['name'], struct.unpack('<i', t['payload'])[0])
                for t in emitted.values() if t['kind'] == 17 and t['target'] == ident}
        assert (('arg:address', 0) in tags) == (name in positive), (name, tags)
        if name in positive:
            proto = emitted[function['target']]
            argument = struct.unpack_from('<II', proto['payload'], 0)[1]
            while emitted[argument]['kind'] in (8, 9, 10, 11):
                argument = emitted[argument]['target']
            assert emitted[argument]['kind'] == 2, (name, emitted[argument])
            target = emitted[argument]['target']
            assert emitted[target]['kind'] == 18 and emitted[target]['name'] == 'user', (name, emitted[target])
    run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'forwarded-import.bc',
        '-o', work / 'forwarded-twice.bc', env=env)
    repeated = run('llvm-dis', work / 'forwarded-twice.bc', '-o', '-').stdout
    assert re.findall(r'!\{!"btf_decl_tag", !"arg:address"\}', repeated) == re.findall(
        r'!\{!"btf_decl_tag", !"arg:address"\}', after)
    print('forwarded_user_addresses positives=3 excluded=15 source_types_and_bodies_preserved PASS')


def static_call_controls(work, plugin, static_plugin):
    """The native boundary survives later lowering; ordinary bindings still lower."""
    fixture = Path(__file__).resolve().parents[1] / 'static_calls' / 'fixture.c'
    source = fixture.read_text()
    (work / 'static-source.c').write_text(source + '''
extern long __ebpfos_bound_sample(long);
long early_bound_caller(long n) { return __ebpfos_bound_sample(n); }
''')
    (work / 'static-image.c').write_text(source + '''
__attribute__((btf_decl_tag("bpf_kfunc")))
long __SCT__sample(long n) { return n; }
''')
    (work / 'static-set.def').write_text('''
NATIVE_STATIC_CALL(__ebpfos_bound_sample, __SCT__sample, static_call_key, func, 0)
NATIVE_ALIAS(__SCT__sample, __SCT__sample)
''')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'static-source.c', '-o', work / 'static-source.bc')
    run('clang', '-O1', '-g', '-target', 'bpf', '-c', work / 'static-image.c', '-o', work / 'static-image.o')
    env = {**os.environ, 'EBPFOS_TYPE_BTF': str(work / 'static-image.o'),
           'EBPFOS_STATIC_CALL_BTF': str(work / 'static-image.o'),
           'EBPFOS_NATIVE_SET': str(work / 'static-set.def'),
           'EBPFOS_STATIC_BINDINGS_OUT': str(work / 'static-bindings.json'),
           'EBPFOS_STATIC_CALL_OUT': str(work / 'static-discovery.json')}
    static = '-load-pass-plugin=' + str(static_plugin.resolve())
    failed = run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-btf-types', work / 'static-source.bc',
                 '-disable-output', env=env, good=False)
    assert 'unmaterialized native function address in global initializer sample_reference' in failed.stderr
    print('native_static_call_data_initializer_refusal PASS')
    # Keep the code-reference checks separate from the unsupported stored
    # address. Removing a test initializer supplies no source/runtime credit.
    source = source.replace(
        'const struct binding_reference { binding_function call; } sample_reference = { __SCT__sample };',
        'struct binding_reference { binding_function call; };')
    (work / 'static-source.c').write_text(source + '''
extern long __ebpfos_bound_sample(long);
long early_bound_caller(long n) { return __ebpfos_bound_sample(n); }
''')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'static-source.c', '-o', work / 'static-source.bc')
    run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'static-source.bc',
        '-o', work / 'static-native.bc', env=env)
    before = run('llvm-dis', work / 'static-native.bc', '-o', '-').stdout
    # Discovery retains the original candidate targets and is read-only.
    run('opt', '-passes=no-op-module', work / 'static-native.bc', '-o', work / 'static-before.bc')
    run('opt', static, '-passes=ebpfos-static-call-discovery,verify', work / 'static-native.bc',
        '-o', work / 'static-discovered.bc', env=env)
    assert (work / 'static-before.bc').read_bytes() == (work / 'static-discovered.bc').read_bytes()
    discovered = {row['key']: row for row in json.loads((work / 'static-discovery.json').read_text())['bindings']}
    assert {row['function'] for row in discovered['__SCK__sample']['known_targets']} == {'target_add', 'target_xor'}
    run('opt', static, '-passes=ebpfos-static-call-lower,verify', work / 'static-native.bc',
        '-o', work / 'static-lowered.bc', env=env)
    after = run('llvm-dis', work / 'static-lowered.bc', '-o', '-').stdout
    rows = {row['key']: row for row in json.loads((work / 'static-bindings.json').read_text())['bindings']}
    assert set(rows) == {'__SCK__same', '__SCK__open'}, rows
    assert re.search(r'declare .*@__SCT__sample\(.*section ".ksyms"', after), after
    assert '@__ebpfos_bound_sample.' not in after, after
    assert '@__ebpfos_targets___SCK__sample' not in after, after

    def body(text, name):
        match = re.search(r'^define [^\n]*@' + name + r'\([^\n]*\{\n(.*?)^}', text, re.M | re.S)
        assert match, name
        # Debug node slot numbers can move when unrelated binding rows appear.
        result = re.sub(r'!\d+', '!slot', match.group(1))
        attributes = dict(re.findall(r'^attributes #(\d+) = (.*)$', text, re.M))
        return re.sub(r'#(\d+)', lambda group: attributes[group[1]], result)

    for name in ('caller', 'early_bound_caller', 'reference', 'update'):
        assert body(before, name) == body(after, name), (name, body(before, name), body(after, name))
    for line in after.splitlines():
        if 'call ' in line and '@__SCT__sample(' in line:
            assert '!ebpfos.native.entry' in line and '!ebpfos.binding ' not in line, line
    assert 'ptr @__SCT__sample' in after, after  # source update and stored function references survive
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'static-lowered.bc',
        '-o', work / 'static-lowered.o')
    relocs = run('llvm-readelf', '-r', work / 'static-lowered.o').stdout
    assert re.search(r'R_BPF_64_32\s+[^\n]*\b__SCT__sample\b', relocs), relocs
    emitted = btf_types(work / 'static-lowered.o')
    assert any(row['kind'] == 12 and row['name'] == '__SCT__sample' and row['count'] == 2
               for row in emitted.values()), emitted
    print('native_static_call_lower_preserves_calls_references_candidates_relocations PASS')
    # .ksyms alone does not opt an ordinary source binding out of lowering.
    marker_free = re.sub(r', !ebpfos\.native\.entry !\d+', '', before)
    marker_free = re.sub(r' !ebpfos\.native\.entry !\d+', '', marker_free)
    (work / 'static-unmarked.ll').write_text(marker_free)
    run('opt', static, '-passes=ebpfos-static-call-lower,verify', work / 'static-unmarked.ll',
        '-disable-output', env=env)
    ordinary = {row['key'] for row in json.loads((work / 'static-bindings.json').read_text())['bindings']}
    assert ordinary == {'__SCK__sample', '__SCK__same', '__SCK__open'}, ordinary
    print('unmarked_static_call_lower_default PASS')


def reconciliation_controls(work, plugin):
    """Late imports keep lowered frames; source reconstruction stays strict."""
    source = r'''
extern unsigned long native_direct(unsigned long) __attribute__((section(".ksyms")));
static __attribute__((always_inline)) inline unsigned long native_frame(unsigned long n) {
    return n * 17 + 3;
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_frame) const __attribute__((used)) retained = &native_frame;
#endif
unsigned long caller(unsigned long n) { return native_direct(n) ^ native_frame(n); }
'''
    (work/'reconcile.c').write_text(source)
    (work/'reconcile-image.c').write_text('''
__attribute__((btf_decl_tag("bpf_kfunc"))) unsigned long native_direct(unsigned long n) { return n; }
__attribute__((btf_decl_tag("bpf_kfunc"))) unsigned long native_frame(unsigned long n) { return n; }
''')
    (work/'reconcile.def').write_text('NATIVE_FUNCTION(native_direct, native_direct, 0)\n'
                                    'NATIVE_INLINE_FUNCTION(native_frame, native_frame, 0)\n')
    run('clang','-O1','-g','-target','bpf','-emit-llvm','-c',work/'reconcile.c','-o',work/'reconcile.bc')
    run('clang','-O1','-g','-DRETAIN_ORIGINAL','-emit-llvm','-c',work/'reconcile.c','-o',work/'reconcile-template.bc')
    run('clang','-O1','-g','-target','bpf','-c',work/'reconcile-image.c','-o',work/'reconcile-image.o')
    env={**os.environ,'EBPFOS_NATIVE_SET':str(work/'reconcile.def'),
         'EBPFOS_TYPE_BTF':str(work/'reconcile-image.o'),
         'EBPFOS_NATIVE_INLINE_IR':str(work/'reconcile-template.bc')}
    before=run('llvm-dis',work/'reconcile.bc','-o','-').stdout
    assert 'inlinedAt:' in before
    without={k:v for k,v in env.items() if k!='EBPFOS_NATIVE_INLINE_IR'}
    for label,settings in [('retained',env),('absent',without)]:
        result=run('opt',plugin,'-passes=ebpfos-native-reconcile,verify',work/'reconcile.bc',
                   '-o',work/('reconciled-'+label+'.bc'),env=settings)
        assert '"native_inline_frames":0' in result.stdout and '"native_entries":1' in result.stdout
        run('llvm-diff',work/'reconcile.bc',work/('reconciled-'+label+'.bc'),'caller')
        default=run('opt',plugin,'-passes=ebpfos-native-set,verify',work/'reconcile.bc',
                    '-o',work/('default-'+label+'.bc'),env=settings)
        assert '"native_inline_frames":0' in default.stdout and '"native_entries":1' in default.stdout
        assert (work/('default-'+label+'.bc')).read_bytes()==(work/('reconciled-'+label+'.bc')).read_bytes()
    # Source-x86 frames still require the real native template. A BPF target
    # selects the existing late pass; it grants no source reconstruction fact.
    run('clang','-O1','-g','-emit-llvm','-c',work/'reconcile.c','-o',work/'reconcile-x86.bc')
    missing=run('opt',plugin,'-passes=ebpfos-native-set,verify',work/'reconcile-x86.bc',
                '-disable-output',env=without,good=False)
    assert 'native inline frames require EBPFOS_NATIVE_INLINE_IR' in missing.stderr
    run('opt',plugin,'-passes=ebpfos-native-reconcile,verify',work/'reconciled-absent.bc',
        '-o',work/'reconciled-twice.bc',env=without)
    run('llvm-diff',work/'reconciled-absent.bc',work/'reconciled-twice.bc')
    for name in ['reconcile','reconciled-absent']:
        run('llc','-mtriple=bpf','-mcpu=v4','-filetype=obj',work/(name+'.bc'),'-o',work/(name+'.o'))
        run('llvm-objcopy','--dump-section','.text='+str(work/(name+'.text')),work/(name+'.o'))
    assert (work/'reconcile.text').read_bytes()==(work/'reconciled-absent.text').read_bytes()
    (work/'reconcile-bad.c').write_text(source.replace('native_direct(unsigned long)',
                                                     'native_direct(unsigned int)'))
    run('clang','-O1','-g','-target','bpf','-emit-llvm','-c',work/'reconcile-bad.c','-o',work/'reconcile-bad.bc')
    for passes in ['ebpfos-native-set','ebpfos-native-reconcile']:
        refused=run('opt',plugin,'-passes='+passes+',verify',work/'reconcile-bad.bc',
                    '-disable-output',env=without,good=False)
        assert 'source ABI differs' in refused.stderr
    print('native_reconcile_source_target_missing_template_strict_ABI_unchanged_body_bytecode_idempotence PASS')


def inline_frame_controls(work, plugin):
    """Original retained graph, source identity and all frame uses are required."""
    source = work / 'inline-source.c'
    source.write_text(r'''
static __attribute__((always_inline)) inline unsigned long native_frame(void) {
    unsigned long value;
    asm volatile("" : "=r"(value));
    return (value << 3) ^ 17;
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_frame) const __attribute__((used)) retained = &native_frame;
#endif
unsigned long caller(unsigned long extra) { return native_frame() + extra; }
''')
    (work / 'inline-image.c').write_text('''
__attribute__((btf_decl_tag("bpf_kfunc")))
unsigned long native_frame(void) { return 0; }
''')
    (work / 'inline-set.def').write_text('NATIVE_INLINE_FUNCTION(native_frame, native_frame, 0)\n')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'inline-source.bc')
    run('clang', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'inline-template.bc')
    run('clang', '-O1', '-g', '-target', 'bpf', '-c', work / 'inline-image.c', '-o', work / 'inline-image.o')
    env = {**os.environ, 'EBPFOS_NATIVE_SET': str(work / 'inline-set.def'),
           'EBPFOS_TYPE_BTF': str(work / 'inline-image.o'),
           'EBPFOS_NATIVE_INLINE_IR': str(work / 'inline-template.bc')}
    before = run('llvm-dis', work / 'inline-source.bc', '-o', '-').stdout
    result = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'inline-source.bc',
                 '-o', work / 'inline-import.bc', env=env)
    assert '"native_inline_frames":1' in result.stdout, result.stdout
    after = run('llvm-dis', work / 'inline-import.bc', '-o', '-').stdout
    assert ' asm ' not in after and re.search(r'call i64 @native_frame\(\)', after), after
    assert re.search(r'add i64 .*%0', after), after  # outer caller arithmetic survives
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'inline-import.bc', '-o', work / 'inline-import.o')
    relocs = run('llvm-readelf', '-r', work / 'inline-import.o').stdout
    assert re.search(r'R_BPF_64_32\s+[^\n]*\bnative_frame\b', relocs), relocs
    emitted = btf_types(work / 'inline-import.o')
    assert any(t['kind'] == 12 and t['name'] == 'native_frame' and t['count'] == 2 for t in emitted.values())
    repeated = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'inline-import.bc',
                   '-disable-output', env={k: v for k, v in env.items() if k != 'EBPFOS_NATIVE_INLINE_IR'})
    assert '"native_inline_frames":0' in repeated.stdout
    absent = {k: v for k, v in env.items() if k != 'EBPFOS_NATIVE_SET'}
    run('opt', '-passes=no-op-module', work / 'inline-source.bc', '-o', work / 'inline-noop.bc')
    run('opt', plugin, '-passes=ebpfos-native-set', work / 'inline-source.bc', '-o', work / 'inline-absent.bc', env=absent)
    assert (work / 'inline-noop.bc').read_bytes() == (work / 'inline-absent.bc').read_bytes()
    print('native_inline_exact_graph_source_identity_outer_body_relocation_noop_idempotence PASS')
    assembly = next(line for line in before.splitlines() if ' asm ' in line)
    shift = next(line for line in before.splitlines() if ' = shl ' in line)
    scalar = next(line for line in before.splitlines() if ' = xor ' in line)
    scalar_value = scalar.strip().split(' = ')[0]
    intermediate = shift.strip().split(' = ')[0]
    caller_dbg = re.search(r'\n  ret i64 .*?!dbg !(\d+)', before)[1]
    changed = {
        'opcode': before.replace(' = shl ', ' = lshr '),
        'constant': before.replace(', 17, !dbg', ', 19, !dbg'),
        'flags': before.replace(' = shl i64 ', ' = shl nsw i64 '),
        'effect': before.replace('asm sideeffect ', 'asm '),
        'explicit_notail': before.replace(assembly, assembly.replace('tail call', 'notail call')),
        'checksum': re.sub(r'checksum: "[0-9a-f]+"', 'checksum: "' + '0' * 32 + '"', before),
        'source_type': before.replace('encoding: DW_ATE_unsigned', 'encoding: DW_ATE_signed'),
        'incomplete': before.replace(scalar, re.sub(r'!dbg !\d+', '!dbg !' + caller_dbg, scalar)),
        'intermediate_escape': before.replace('  ret i64 ', f'  call void @escape(i64 {intermediate})\n  ret i64 ') + '\ndeclare void @escape(i64)\n',
        'foreign_instruction': before.replace(shift, '  call void @escape(i64 0)\n' + shift) + '\ndeclare void @escape(i64)\n',
        'split_frame': before.replace(shift, '  br label %split\nsplit:\n' + shift),
        'missing_result_use': re.sub(r'( = add i64 )' + re.escape(scalar_value) + r',', r'\g<1>0,', before),
    }
    for name, ir in changed.items():
        assert ir != before, name
        (work / 'inline-negative.ll').write_text(ir)
        refused = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'inline-negative.ll',
                      '-o', work / 'inline-refused.bc', env=env)
        if name == 'missing_result_use':
            assert '"native_inline_frames":1' in refused.stdout and '"native_inline_refusals":0' in refused.stdout
            restored = run('llvm-dis', work / 'inline-refused.bc', '-o', '-').stdout
            assert ' asm ' not in restored and 'call i64 @native_frame()' in restored
            print('native_inline_unused_result_preserves_complete_effect PASS')
            continue
        assert 'refused frame' in refused.stderr, (name, refused.stderr)
        refusals = 2 if name == 'split_frame' else 1
        assert f'"native_inline_refusals":{refusals}' in refused.stdout, (name, refused.stdout)
        run('opt', '-passes=no-op-module', work / 'inline-negative.ll', '-o', work / 'inline-control.bc')
        refused_ir = run('llvm-dis', work / 'inline-refused.bc', '-o', '-').stdout.splitlines()[1:]
        control_ir = run('llvm-dis', work / 'inline-control.bc', '-o', '-').stdout.splitlines()[1:]
        assert refused_ir == control_ir, name
        print('native_inline_' + name + '_refusal PASS')
    missing = {k: v for k, v in env.items() if k != 'EBPFOS_NATIVE_INLINE_IR'}
    failed = run('opt', plugin, '-passes=ebpfos-native-set', work / 'inline-source.bc', '-disable-output', env=missing, good=False)
    assert 'EBPFOS_NATIVE_INLINE_IR' in failed.stderr
    retained = run('llvm-dis', work / 'inline-template.bc', '-o', '-').stdout
    incompatible = retained.replace('define internal i64 @native_frame', 'define internal ghccc i64 @native_frame')
    assert incompatible != retained
    (work / 'inline-template-incompatible.ll').write_text(incompatible)
    failed = run('opt', plugin, '-passes=ebpfos-native-set', work / 'inline-source.bc', '-disable-output',
                 env={**env, 'EBPFOS_NATIVE_INLINE_IR': str(work / 'inline-template-incompatible.ll')}, good=False)
    assert 'single fixed-argument scalar or void boundary' in failed.stderr
    print('native_inline_template_calling_convention_refusal PASS')
    source.write_text(source.read_text() + '\nunsigned long other_caller(unsigned long extra) { return native_frame() + extra; }\n')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'inline-source.bc')
    run('clang', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'inline-template.bc')
    mixed = run('llvm-dis', work / 'inline-source.bc', '-o', '-').stdout.replace(' = shl ', ' = lshr ', 1)
    (work / 'inline-mixed.ll').write_text(mixed)
    partial = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'inline-mixed.ll', '-o', work / 'inline-mixed.bc', env=env)
    assert '"native_inline_frames":1' in partial.stdout and '"native_inline_refusals":1' in partial.stdout, partial.stdout
    mixed_after = run('llvm-dis', work / 'inline-mixed.bc', '-o', '-').stdout
    assert mixed_after.count(' asm ') == 1 and mixed_after.count('call i64 @native_frame()') == 1, mixed_after
    print('native_inline_mixed_module_restores_match_and_preserves_refused_frame PASS')
    (work / 'inline-set.def').write_text('NATIVE_INLINE_FUNCTION(native_frame, other_name, 0)\n')
    failed = run('opt', plugin, '-passes=ebpfos-native-set', work / 'inline-source.bc', '-disable-output', env=env, good=False)
    assert 'invalid native set' in failed.stderr
    print('native_inline_missing_template_unequal_names_refusal PASS')



def void_inline_frame_controls(work, plugin):
    """A complete void frame preserves all effects and has no escaped values."""
    source = work / 'void-inline-source.c'
    source.write_text(r"""
static __attribute__((always_inline)) inline void native_void_frame(void) {
    unsigned long value;
    asm volatile("" : "=r"(value) : : "memory");
    asm volatile("" : : "r"(value) : "memory");
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_void_frame) const __attribute__((used)) retained = &native_void_frame;
#endif
extern void observer(unsigned long);
void void_caller(void) { observer(1); native_void_frame(); observer(2); }
""")
    (work / 'void-inline-image.c').write_text('void native_void_frame(void) {}\n')
    (work / 'void-inline-set.def').write_text('NATIVE_INLINE_FUNCTION(native_void_frame, native_void_frame, 0)\n')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'void-inline-source.bc')
    run('clang', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'void-inline-template.bc')
    run('clang', '-O1', '-g', '-target', 'bpf', '-c', work / 'void-inline-image.c', '-o', work / 'void-inline-image.o')
    env = {**os.environ, 'EBPFOS_NATIVE_SET': str(work / 'void-inline-set.def'),
           'EBPFOS_TYPE_BTF': str(work / 'void-inline-image.o'),
           'EBPFOS_NATIVE_INLINE_IR': str(work / 'void-inline-template.bc')}
    before = run('llvm-dis', work / 'void-inline-source.bc', '-o', '-').stdout
    result = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'void-inline-source.bc',
                 '-o', work / 'void-inline-import.bc', env=env)
    assert '"native_inline_frames":1' in result.stdout, result.stdout
    after = run('llvm-dis', work / 'void-inline-import.bc', '-o', '-').stdout
    assert ' asm ' not in after and re.search(r'call void @native_void_frame\(\)', after), after
    assert after.index('call void @observer(i64 noundef 1)') < after.index('call void @native_void_frame()') < after.index('call void @observer(i64 noundef 2)'), after
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'void-inline-import.bc', '-o', work / 'void-inline-import.o')
    relocs = run('llvm-readelf', '-r', work / 'void-inline-import.o').stdout
    assert re.search(r'R_BPF_64_32\s+[^\n]*\bnative_void_frame\b', relocs), relocs
    emitted = btf_types(work / 'void-inline-import.o')
    func = next(t for t in emitted.values() if t['kind'] == 12 and t['name'] == 'native_void_frame')
    proto = emitted[func['target']]
    assert func['count'] == 2 and proto['kind'] == 13 and proto['target'] == 0 and proto['count'] == 0
    run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'void-inline-import.bc',
        '-o', work / 'void-inline-twice.bc', env=env)
    run('opt', '-passes=no-op-module', work / 'void-inline-import.bc', '-o', work / 'void-inline-control.bc')
    assert (work / 'void-inline-twice.bc').read_bytes() == (work / 'void-inline-control.bc').read_bytes()
    print('native_void_inline_exact_effects_outer_calls_btf_relocation_idempotence PASS')
    instructions = [line for line in before.splitlines() if ' asm ' in line]
    output = instructions[0].strip().split(' = ')[0]
    non_tail = before
    for instruction in instructions:
        non_tail = non_tail.replace(instruction, instruction.replace('tail call ', 'call '))
    assert non_tail != before
    (work / 'void-inline-non-tail.ll').write_text(non_tail)
    restored = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'void-inline-non-tail.ll',
                   '-o', work / 'void-inline-non-tail.bc', env=env)
    assert '"native_inline_frames":1' in restored.stdout and '"native_inline_refusals":0' in restored.stdout
    print('native_void_inline_assembly_tail_hint_is_not_a_C_tail_transfer PASS')
    changed = {
        'effect': before.replace('asm sideeffect ', 'asm ', 1),
        'memory_clobber': before.replace('~{memory},', '', 1),
        'checksum': re.sub(r'checksum: "[0-9a-f]+"', 'checksum: "' + '0' * 32 + '"', before),
        'incomplete': before.replace(instructions[1] + '\n', ''),
        'intermediate_escape': before.replace(instructions[1], instructions[1] + '\n  call void @observer(i64 ' + output + ')'),
        'foreign_instruction': before.replace(instructions[1], '  call void @observer(i64 3)\n' + instructions[1]),
        'split_frame': before.replace(instructions[1], '  br label %split\nsplit:\n' + instructions[1]),
        'explicit_notail': before.replace(instructions[0], instructions[0].replace('tail call ', 'notail call ')),
    }
    for name, ir in changed.items():
        assert ir != before, name
        (work / 'void-inline-negative.ll').write_text(ir)
        refused = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'void-inline-negative.ll',
                      '-o', work / 'void-inline-refused.bc', env=env)
        refusals = 2 if name == 'split_frame' else 1
        assert f'"native_inline_refusals":{refusals}' in refused.stdout and 'refused frame' in refused.stderr, (name, refused)
        run('opt', '-passes=no-op-module', work / 'void-inline-negative.ll', '-o', work / 'void-inline-control.bc')
        refused_ir = run('llvm-dis', work / 'void-inline-refused.bc', '-o', '-').stdout.splitlines()[1:]
        control_ir = run('llvm-dis', work / 'void-inline-control.bc', '-o', '-').stdout.splitlines()[1:]
        assert refused_ir == control_ir, name
        print('native_void_inline_' + name + '_refusal PASS')

    source.write_text(source.read_text() + '''
void cloned_void_caller(unsigned choose) {
    if (choose) { observer(3); native_void_frame(); observer(4); }
    else { observer(5); native_void_frame(); observer(6); }
}
''')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'void-cloned.bc')
    run('clang', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'void-cloned-template.bc')
    ir = run('llvm-dis', work / 'void-cloned.bc', '-o', '-').stdout
    helper = re.search(r'!(\d+) = distinct !DISubprogram\(name: "native_void_frame"', ir).group(1)
    locations = list(re.finditer(r'!(\d+) = !DILocation\([^\n]*scope: !' + helper + r', inlinedAt: !(\d+)\)', ir))
    callers = list(dict.fromkeys(m.group(2) for m in locations))
    assert len(callers) == 3, callers
    for location in reversed(locations):
        if location.group(2) == callers[2]:
            changed = location.group().rsplit('inlinedAt: !', 1)[0] + 'inlinedAt: !' + callers[1] + ')'
            ir = ir[:location.start()] + changed + ir[location.end():]
    (work / 'void-cloned.ll').write_text(ir)
    result = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'void-cloned.ll',
                 '-o', work / 'void-cloned-import.bc', env={**env, 'EBPFOS_NATIVE_INLINE_IR': str(work / 'void-cloned-template.bc')})
    assert '"native_inline_frames":3' in result.stdout, result.stdout
    after = run('llvm-dis', work / 'void-cloned-import.bc', '-o', '-').stdout
    assert ' asm ' not in after and after.count('call void @native_void_frame()') == 3
    assert 'br i1 ' in after
    print('native_void_cloned_complete_blocks_preserve_caller_branch PASS')


def unsupported_inline_frame_controls(work, plugin):
    # A registered source boundary may be callable directly even though the
    # canonical inline restorer cannot reconstruct its argument/control flow.
    # Declining that transformation must preserve the existing compiler input.
    source = work / 'unsupported-inline.c'
    source.write_text(r'''
extern volatile unsigned int condition;
static __attribute__((always_inline)) inline unsigned long native_argument_frame(unsigned long input) {
    unsigned long value;
    asm volatile("" : "=r"(value) : "r"(input));
    return value ^ input;
}
static __attribute__((always_inline)) inline unsigned long native_multiblock_frame(void) {
    unsigned long value;
    if (condition) asm volatile("" : "=r"(value) : "i"(3));
    else asm volatile("" : "=r"(value) : "i"(4));
    return value;
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_argument_frame) const __attribute__((used)) retained_argument = &native_argument_frame;
static __typeof__(&native_multiblock_frame) const __attribute__((used)) retained_multiblock = &native_multiblock_frame;
#endif
unsigned long argument_caller(unsigned long input) { return native_argument_frame(input) + 1; }
unsigned long chain_caller(unsigned long input) { return native_argument_frame(native_argument_frame(input)) + 3; }
unsigned long multiblock_caller(void) { return native_multiblock_frame() + 1; }
''')
    (work / 'unsupported-inline-image.c').write_text('''
unsigned long native_argument_frame(unsigned long input) { return input; }
unsigned long native_multiblock_frame(void) { return 0; }
''')
    selection = work / 'unsupported-inline.def'
    selection.write_text('NATIVE_INLINE_FUNCTION(native_argument_frame, native_argument_frame, 0)\n'
                         'NATIVE_INLINE_FUNCTION(native_multiblock_frame, native_multiblock_frame, 0)\n')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'unsupported-inline.bc')
    run('clang', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'unsupported-template.bc')
    run('clang', '-O1', '-g', '-target', 'bpf', '-c', work / 'unsupported-inline-image.c', '-o', work / 'unsupported-image.o')
    env = {**os.environ, 'EBPFOS_NATIVE_SET': str(selection),
           'EBPFOS_TYPE_BTF': str(work / 'unsupported-image.o'),
           'EBPFOS_NATIVE_INLINE_IR': str(work / 'unsupported-template.bc')}
    baseline = work / 'unsupported-noop.bc'
    run('opt', '-passes=no-op-module', work / 'unsupported-inline.bc', '-o', baseline)
    result = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'unsupported-inline.bc',
                 '-o', work / 'unsupported-import.bc', env=env)
    assert '"native_inline_frames":3' in result.stdout and '"native_inline_refusals":4' in result.stdout
    imported = run('llvm-dis', work / 'unsupported-import.bc', '-o', '-').stdout
    assert re.search(r'call i64 @native_argument_frame\(i64 noundef %0\)', imported), imported
    assert imported.count('call i64 @native_argument_frame(') == 3
    assert 'multi-block boundary uses existing lowering' in result.stderr
    before = run('llvm-dis', baseline, '-o', '-').stdout
    pattern = r'^define [^\n]*@multiblock_caller\([^\n]*\).*?^}'
    def unchanged_frame(ir):
        frame = re.search(pattern, ir, re.M | re.S)[0]
        groups = dict(re.findall(r'^attributes #(\d+) = \{([^\n]*)\}', ir, re.M))
        frame = re.sub(r'#(\d+)', lambda match: groups[match[1]], frame)
        frame = '\n'.join(line for line in frame.splitlines() if '@llvm.dbg.' not in line)
        frame = re.sub(r',? !(?:dbg|srcloc) !\d+', '', frame)
        nodes = dict(re.findall(r'^!(\d+) = ([^\n]*)', ir, re.M))
        def expand(number, visited=frozenset()):
            assert number not in visited, 'unexpected cyclic semantic metadata in control'
            return re.sub(r'!(\d+)', lambda match: expand(match[1], visited | {number}), nodes[number])
        return re.sub(r'!(\d+)', lambda match: expand(match[1]), frame)
    assert unchanged_frame(before) == unchanged_frame(imported)
    print('native_inline_scalar_argument_recovered_multiblock_unchanged PASS')

    # Each occurrence of a formal must bind the same actual value. A different
    # external value in the second use must leave the complete frame intact.
    line = next(line for line in before.splitlines() if ' = xor i64 ' in line)
    caller_loc = re.search(r'\n  ret i64 .*?!dbg !(\d+)', before)[1]
    inconsistent = before.replace(line, line.replace(', %0,', ', %extra,'))
    entry = before.index('define dso_local i64 @argument_caller')
    first = inconsistent.index('\n  ', entry)
    inconsistent = inconsistent[:first] + f'\n  %extra = add i64 %0, 7, !dbg !{caller_loc}' + inconsistent[first:]
    assert inconsistent != before
    (work / 'argument-inconsistent.ll').write_text(inconsistent)
    refused = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'argument-inconsistent.ll',
                  '-o', work / 'argument-inconsistent.bc', env=env)
    assert '"native_inline_frames":2' in refused.stdout
    assert 'inline instruction graph differs' in refused.stderr
    print('native_inline_repeated_formal_must_have_one_actual_value PASS')
    computational = source.read_text().replace('asm volatile("" : "=r"(value) : "r"(input));',
                                               'asm("" : "=r"(value) : "r"(input));', 1)
    source.write_text(computational)
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'computational-inline.bc')
    run('clang', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'computational-template.bc')
    preserved = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'computational-inline.bc',
                    '-o', work / 'computational-import.bc',
                    env={**env, 'EBPFOS_NATIVE_INLINE_IR': str(work / 'computational-template.bc')})
    run('opt', '-passes=no-op-module', work / 'computational-inline.bc', '-o', work / 'computational-noop.bc')
    assert '"native_inline_frames":0' in preserved.stdout
    assert (work / 'computational-import.bc').read_bytes() == (work / 'computational-noop.bc').read_bytes()
    print('native_inline_computational_scalar_frame_keeps_existing_lowering PASS')



def constant_inline_frame_controls(work, plugin):
    source = work / 'constant-inline.c'
    source.write_text(r"""
static __attribute__((always_inline)) inline void native_constant_frame(unsigned index, unsigned long value) {
    asm volatile("" : : "r"(index), "r"((unsigned)value), "r"((unsigned)(value >> 32)) : "memory");
}
static __attribute__((always_inline)) inline unsigned long native_discarded_frame(unsigned input) {
    unsigned long value;
    asm volatile("" : "=r"(value) : "r"(input) : "memory");
    return value ^ input;
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_constant_frame) const __attribute__((used)) retained_constant = &native_constant_frame;
static __typeof__(&native_discarded_frame) const __attribute__((used)) retained_discarded = &native_discarded_frame;
#endif
void constant_caller(unsigned index) { native_constant_frame(index, 0x1234567887654321UL); }
void zero_caller(void) { native_constant_frame(7, 0); }
void dynamic_caller(unsigned index, unsigned long value) { native_constant_frame(index, value); }
void discarded_caller(unsigned input) { (void)native_discarded_frame(input); }
""")
    image = work / 'constant-image.c'
    image.write_text('void native_constant_frame(unsigned index, unsigned long value) {}\n'
                     'unsigned long native_discarded_frame(unsigned input) { return input; }\n')
    selection = work / 'constant-inline.def'
    selection.write_text('NATIVE_INLINE_FUNCTION(native_constant_frame, native_constant_frame, 0)\n'
                         'NATIVE_INLINE_FUNCTION(native_discarded_frame, native_discarded_frame, 0)\n')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'constant-inline.bc')
    run('clang', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'constant-template.bc')
    run('clang', '-O1', '-g', '-target', 'bpf', '-c', image, '-o', work / 'constant-image.o')
    env = {**os.environ, 'EBPFOS_NATIVE_SET': str(selection),
           'EBPFOS_TYPE_BTF': str(work / 'constant-image.o'),
           'EBPFOS_NATIVE_INLINE_IR': str(work / 'constant-template.bc')}
    result = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'constant-inline.bc',
                 '-o', work / 'constant-import.bc', env=env)
    assert '"native_inline_frames":4' in result.stdout and '"native_inline_refusals":0' in result.stdout, result
    after = run('llvm-dis', work / 'constant-import.bc', '-o', '-').stdout
    assert ' asm ' not in after and after.count('call void @native_constant_frame(') == 3
    assert re.search(r'call void @native_constant_frame\(i32 noundef %0, i64 noundef 1311768467139281697\)', after), after
    assert re.search(r'call void @native_constant_frame\(i32 noundef 7, i64 noundef 0\)', after), after
    assert 'call i64 @native_discarded_frame(' in after
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'constant-import.bc', '-o', work / 'constant-import.o')
    print('native_inline_constant_specialization_and_discarded_effect PASS')
    retained = run('llvm-dis', work / 'constant-template.bc', '-o', '-').stdout
    unsafe = retained.replace(' = xor i64 ', ' = udiv i64 ')
    assert unsafe != retained
    (work / 'constant-unsafe-template.ll').write_text(unsafe)
    refused = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'constant-inline.bc',
                  '-o', work / 'constant-unsafe.bc',
                  env={**env, 'EBPFOS_NATIVE_INLINE_IR': str(work / 'constant-unsafe-template.ll')})
    assert '"native_inline_frames":3' in refused.stdout and '"native_inline_refusals":1' in refused.stdout, refused
    print('native_inline_discarded_result_must_have_nontrapping_suffix PASS')
    before = run('llvm-dis', work / 'constant-inline.bc', '-o', '-').stdout
    dynamic = re.search(r'^define [^\n]*@dynamic_caller\([^\n]*\).*?^}', before, re.M | re.S)[0]
    unoptimized = before.replace(dynamic, dynamic.replace('i64 %1', 'i64 1311768467139281697'))
    assert unoptimized != before
    (work / 'constant-unfolded.ll').write_text(unoptimized)
    preserved = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'constant-unfolded.ll',
                    '-o', work / 'constant-unfolded.bc', env=env)
    assert '"native_inline_frames":4' in preserved.stdout and '"native_inline_refusals":0' in preserved.stdout, preserved
    print('native_inline_unfolded_constant_graph_remains_supported PASS')
    negatives = {
        'false_debug_constant': before.replace('metadata i64 1311768467139281697,', 'metadata i64 1311768467139281698,'),
        'changed_assembly_operand': before.replace('i32 -2023406815, i32 305419896)', 'i32 -2023406814, i32 305419896)'),
        'missing_debug_constant': re.sub(r'^.*@llvm.dbg.value\(metadata i64 1311768467139281697,.*\n', '', before, flags=re.M),
    }
    discarded = re.search(r'^define [^\n]*@discarded_caller\([^\n]*\).*?^}', before, re.M | re.S)[0]
    assembly = next(line for line in discarded.splitlines() if ' asm ' in line)
    output = assembly.strip().split(' = ')[0]
    negatives['discarded_intermediate_escape'] = before.replace(assembly, assembly + '\n  call void @escape(i64 ' + output + ')') + '\ndeclare void @escape(i64)\n'
    for name, ir in negatives.items():
        assert ir != before, name
        (work / 'constant-negative.ll').write_text(ir)
        refused = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'constant-negative.ll',
                      '-o', work / 'constant-negative.bc', env=env)
        assert '"native_inline_frames":3' in refused.stdout and '"native_inline_refusals":1' in refused.stdout, (name, refused)
        surviving = run('llvm-dis', work / 'constant-negative.bc', '-o', '-').stdout
        assert ' asm sideeffect ' in surviving
        print('native_inline_constant_' + name + '_refusal PASS')



def promoted_pointer_frame_controls(work, plugin):
    source = work / 'promoted-pointer.c'
    source.write_text(r"""
static __attribute__((always_inline)) inline void native_promoted_frame(unsigned *low, unsigned *high) {
    unsigned a, b;
    asm volatile("" : "=r"(a), "=r"(b) : "r"(*low), "r"(*high) : "memory");
    *low = a;
    *high = b;
}
#ifdef RETAIN_ORIGINAL
static __typeof__(&native_promoted_frame) const __attribute__((used)) retained = &native_promoted_frame;
#endif
unsigned long promoted_caller(unsigned low, unsigned high) {
    native_promoted_frame(&low, &high);
    return ((unsigned long)high << 32) | low;
}
void pointer_caller(unsigned *low, unsigned *high) { native_promoted_frame(low, high); }
unsigned long many_caller(unsigned low, unsigned high) {
__MANY_NATIVE_CALLS__
    return ((unsigned long)high << 32) | low;
}
""".replace('__MANY_NATIVE_CALLS__', '\n'.join('    native_promoted_frame(&low, &high);' for _ in range(80))))
    (work / 'promoted-image.c').write_text('void native_promoted_frame(unsigned *low, unsigned *high) {}\n')
    selection = work / 'promoted-pointer.def'
    selection.write_text('NATIVE_INLINE_FUNCTION(native_promoted_frame, native_promoted_frame, 0)\n')
    run('clang', '-O1', '-g', '-emit-llvm', '-c', source, '-o', work / 'promoted-pointer.bc')
    run('clang', '-O1', '-g', '-DRETAIN_ORIGINAL', '-emit-llvm', '-c', source, '-o', work / 'promoted-template.bc')
    run('clang', '-O1', '-g', '-target', 'bpf', '-c', work / 'promoted-image.c', '-o', work / 'promoted-image.o')
    env = {**os.environ, 'EBPFOS_NATIVE_SET': str(selection),
           'EBPFOS_TYPE_BTF': str(work / 'promoted-image.o'),
           'EBPFOS_NATIVE_INLINE_IR': str(work / 'promoted-template.bc')}
    result = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'promoted-pointer.bc',
                 '-o', work / 'promoted-import.bc', env=env)
    assert '"native_inline_frames":82' in result.stdout and '"native_inline_refusals":0' in result.stdout, result
    after = run('llvm-dis', work / 'promoted-import.bc', '-o', '-').stdout
    assert ' asm ' not in after and after.count('call void @native_promoted_frame(') == 82
    assert '@llvm.lifetime.start' in after and '@llvm.lifetime.end' in after
    run('opt', '-passes=default<O2>,verify', work / 'promoted-import.bc', '-o', work / 'promoted-optimized.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'promoted-optimized.bc', '-o', work / 'promoted.o')
    print('native_inline_promoted_scalar_slots_direct_pointers_chains_and_stack_reuse PASS')
    before = run('llvm-dis', work / 'promoted-pointer.bc', '-o', '-').stdout
    negatives = {
        'asm_clobber': before.replace('~{memory},', ''),
        'pointee_encoding': before.replace('encoding: DW_ATE_unsigned)', 'encoding: DW_ATE_signed)'),
    }
    for name, ir in negatives.items():
        assert ir != before, name
        (work / 'promoted-negative.ll').write_text(ir)
        refused = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'promoted-negative.ll',
                      '-o', work / 'promoted-refused.bc', env=env)
        assert '"native_inline_frames":0' in refused.stdout and 'refused frame' in refused.stderr, (name, refused)
        surviving = run('llvm-dis', work / 'promoted-refused.bc', '-o', '-').stdout
        assert ' asm ' in surviving
        print('native_inline_promoted_' + name + '_refusal PASS')
    retained = run('llvm-dis', work / 'promoted-template.bc', '-o', '-').stdout
    original = re.search(r'^define internal void @native_promoted_frame\([^\n]*\).*?^}', retained, re.M | re.S)[0]
    store = next(line for line in original.splitlines() if 'store i32' in line)
    missing = retained.replace(store + '\n', '')
    (work / 'promoted-missing-store.ll').write_text(missing)
    refused = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'promoted-pointer.bc',
                  '-o', work / 'promoted-missing-store.bc',
                  env={**env, 'EBPFOS_NATIVE_INLINE_IR': str(work / 'promoted-missing-store.ll')})
    assert '"native_inline_frames":0' in refused.stdout, refused
    print('native_inline_promoted_all_output_fields_must_be_stored PASS')
    load = next(line for line in original.splitlines() if ' = load i32' in line)
    ranged = retained.replace(load, load + ', !range !999999') + '\n!999999 = !{i32 0, i32 16}\n'
    (work / 'promoted-range.ll').write_text(ranged)
    refused = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'promoted-pointer.bc',
                  '-o', work / 'promoted-range.bc',
                  env={**env, 'EBPFOS_NATIVE_INLINE_IR': str(work / 'promoted-range.ll')})
    assert '"native_inline_frames":0' in refused.stdout, refused
    print('native_inline_promoted_memory_facts_are_not_erased PASS')


def preparation_catalog_controls(work, plugin, env):
    source = '''struct item { long value; struct item *next; };
enum choice { FIRST, LAST, CHOICE_COUNT };
extern long source_step(long);
long source_alias(const struct item *p, enum choice n) { return source_step(p->value) + n; }
long native_bool(unsigned long a, unsigned long b) { return source_step(a + b); }
long caller(const struct item *p, enum choice n) { return source_alias(p,n) + native_bool(n,n); }
'''
    (work/'catalog.c').write_text(source)
    run('clang','-O1','-g','-fno-inline','-emit-llvm','-c',work/'catalog.c','-o',work/'catalog.bc')
    before=run('llvm-dis',work/'catalog.bc','-o','-').stdout
    (work/'catalog.def').write_text('NATIVE_FUNCTION(source_alias, native_read, KF_TRUSTED_ARGS)\n'
                                 'NATIVE_ARG(native_read, 0, "arg:untrusted")\n'
                                 'NATIVE_FUNCTION(native_bool, native_bool, 0)\n')
    env=dict(env,EBPFOS_NATIVE_SET=str(work/'catalog.def'))
    strict=run('opt',plugin,'-passes=ebpfos-native-set,verify',work/'catalog.bc',
               '-o',work/'strict.bc',env=env,good=False)
    assert 'source ABI differs from matching-image FUNC_PROTO' in strict.stderr
    result=run('opt',plugin,'-passes=ebpfos-native-preparation,verify',work/'catalog.bc',
               '-o',work/'catalog-import.bc',env=env)
    assert 'native preparation deferred native_bool' in result.stderr
    after=run('llvm-dis',work/'catalog-import.bc','-o','-').stdout
    assert re.search(r'declare .*@native_read\(.*section ".ksyms"',after)
    assert '!"arg:untrusted"' in after
    body=lambda text:re.sub(r'!\d+','!slot',re.search(r'^define [^\n]*@native_bool\([^\n]*\{\n(.*?)^}',text,re.M|re.S)[1])
    assert body(before)==body(after)
    assert not re.search(r'declare .*@native_bool\(.*section ".ksyms"',after)
    retry=run('opt',plugin,'-passes=ebpfos-native-set,verify',work/'catalog-import.bc',
              '-o',work/'strict-retry.bc',env=env,good=False)
    assert 'source ABI differs from matching-image FUNC_PROTO' in retry.stderr
    (work/'catalog.def').write_text('NATIVE_FUNCTION(source_alias, native_read, KF_TRUSTED_ARGS)\n'
                                 'NATIVE_ARG(native_read, 10, "arg:untrusted")\n')
    rejected=run('opt',plugin,'-passes=ebpfos-native-preparation,verify',work/'catalog.bc',
                 '-disable-output',env=env,good=False)
    assert 'contract argument index is invalid' in rejected.stderr
    print('preparation_checked_import_deferred_body_and_strict_retry PASS')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--static-plugin', type=Path)
    parser.add_argument('--symbol-control', type=Path,
                        help='existing finite-symbol control after its forward ABI lowering')
    args = parser.parse_args()
    plugin = '-load-pass-plugin=' + str(args.plugin.resolve())
    with tempfile.TemporaryDirectory(prefix='native-set-controls-') as directory:
        work = Path(directory)
        reconciliation_controls(work, plugin)
        inline_frame_controls(work, plugin)
        void_inline_frame_controls(work, plugin)
        unsupported_inline_frame_controls(work, plugin)
        constant_inline_frame_controls(work, plugin)
        promoted_pointer_frame_controls(work, plugin)
        if args.static_plugin:
            static_call_controls(work, plugin, args.static_plugin)
        (work / 'native.c').write_text(NATIVE)
        (work / 'source.c').write_text(SOURCE)
        (work / 'set.def').write_text(LIST)
        run('clang', '-O1', '-g', '-target', 'bpf', '-c', work / 'native.c', '-o', work / 'native.o')
        if args.symbol_control:
            (work/'symbol.def').write_text('NATIVE_FUNCTION(chosen_only_argument, native_single_result, 0)\n')
            symbol_env={**os.environ,'EBPFOS_TYPE_BTF':str(work/'native.o'),
                        'EBPFOS_NATIVE_SET':str(work/'symbol.def')}
            result=run('opt',plugin,'-passes=ebpfos-native-set,verify',args.symbol_control,
                       '-o',work/'symbol-imported.bc',env=symbol_env)
            assert 'NATIVE_SINGLE_SYMBOL_RESULT chosen_only_argument' in result.stderr,result.stderr
            text=run('llvm-dis',work/'symbol-imported.bc','-o','-').stdout
            assert re.search(r'^declare .*ptr @native_single_result\(',text,re.M)
            assert re.search(r'call .*ptr @native_single_result\(',text)
            assert not re.search(r'^define .*@chosen_only_argument\(',text,re.M)
            for target in ('native_read','native_bool'):
                (work/'symbol.def').write_text(f'NATIVE_FUNCTION(chosen_only_argument, {target}, 0)\n')
                refused=run('opt',plugin,'-passes=ebpfos-native-set,verify',args.symbol_control,
                            '-disable-output',env=symbol_env,good=False)
                assert 'source ABI differs' in refused.stderr,refused.stderr
            print('native_single_symbol_result_original_pointer_ABI PASS')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
        env = {**os.environ, 'EBPFOS_TYPE_BTF': str(work / 'native.o'),
               'EBPFOS_NATIVE_SET': str(work / 'set.def')}
        preparation_catalog_controls(work, plugin, env)
        from test_discarded_addressability import controls as addressability_controls
        addressability_controls(work, plugin, env)
        result = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'source.bc',
                     '-o', work / 'imported.bc', env=env)
        assert '"native_bodies":4' in result.stdout, result.stdout
        ir = run('llvm-dis', work / 'imported.bc', '-o', '-').stdout
        for name in ('native_read', 'native_bool', 'native_user'):
            assert re.search(r'declare .*@' + name + r'\(.*section ".ksyms"', ir), ir
        assert re.search(r'define .*@unrelated\(', ir), ir
        assert '!ebpfos.native.source.calls' in ir and '!"source_step"' in ir, ir
        calls = re.findall(r'call .*@native_read\(([^\n]*)', ir)
        assert len(calls) == 2 and all('ptr noundef %0, i32 noundef %1' in call for call in calls), calls
        assert re.search(r'call .*@native_bool\(i32 noundef %1\)', ir), ir
        assert '!"arg:untrusted"' in ir and '!"user"' in ir, ir
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'imported.bc', '-o', work / 'imported.o')
        relocs = run('llvm-readelf', '-r', work / 'imported.o').stdout
        for name in ('native_read', 'native_bool', 'native_user'):
            assert re.search(r'R_BPF_64_32\s+[^\n]*\b' + name + r'\b', relocs), relocs
        emitted = btf_types(work / 'imported.o')
        caller_id = next(i for i, t in emitted.items() if t['kind'] == 12 and t['name'] == 'caller')
        caller_tags = {(t['name'], struct.unpack('<i', t['payload'])[0])
                       for t in emitted.values() if t['kind'] == 17 and t['target'] == caller_id}
        assert ('arg:max:1', 1) in caller_tags, caller_tags
        print('unchanged_scalar_forwarding_preserves_actual_parameter_bound PASS')
        for name in ('native_read', 'native_bool', 'native_user'):
            ident, function = next((i, t) for i, t in emitted.items() if t['kind'] == 12 and t['name'] == name)
            assert function['count'] == 2, function  # BTF_FUNC_EXTERN
            assert emitted[function['target']]['kind'] == 13
            tags = {(t['name'], struct.unpack('<i', t['payload'])[0])
                    for t in emitted.values() if t['kind'] == 17 and t['target'] == ident}
            expected = {('bpf_kfunc', -1)}
            if name == 'native_read':
                expected |= {('arg:untrusted', 0), ('arg:max:1', 1)}
            if name == 'native_bool':
                expected.add(('arg:max:3', 0))
            if name == 'native_user':
                expected.add(('arg:address', 0))
            assert tags == expected, (name, tags)
        assert any(t['kind'] == 18 and t['name'] == 'user' for t in emitted.values()), emitted
        run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'imported.bc',
            '-o', work / 'twice.bc', env=env)
        twice = run('llvm-dis', work / 'twice.bc', '-o', '-').stdout
        second = re.findall(r'call .*@native_read\([^\n]*!ebpfos.native.entry !(\d+)', twice)[1]
        assert re.search(r'!' + second + r' = !\{!"source_alias", !"native_read",', twice), twice
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'twice.bc', '-o', work / 'twice.o')
        print('imports_aliases_body_edges_bool_type_tag_relocations_extern_btf PASS')
        for label, value, expected_error in [
                ('zero', '0', 'missing or invalid enum sentinel'),
                ('negative', '-1', 'enum sentinel must be positive'),
                ('mismatched', '5', 'image is missing declared parameter DECL_TAG'),
                ('overflow', '4294967297ULL', 'configured count exceeds')]:
            source = work / ('count-' + label + '.c')
            image = work / ('count-' + label + '.o')
            source.write_text(NATIVE.replace('__native_count_native_bool_0 = 4',
                                             '__native_count_native_bool_0 = ' + value))
            run('clang', '-O1', '-g', '-target', 'bpf', '-c', source, '-o', image)
            failed = run('opt', plugin, '-passes=ebpfos-native-set', work / 'source.bc',
                         '-disable-output', env={**env, 'EBPFOS_TYPE_BTF': str(image)}, good=False)
            assert expected_error in failed.stderr, failed.stderr
            print('configured_count_' + label + '_refusal PASS')
        # No list means the pass is an exact no-op, including its metadata kinds.
        no_list = {key: value for key, value in os.environ.items()
                   if key not in ('EBPFOS_NATIVE_SET', 'EBPFOS_TYPE_BTF')}
        run('opt', plugin, '-passes=ebpfos-native-set', work / 'source.bc', '-o', work / 'disabled.bc', env=no_list)
        run('opt', '-passes=no-op-module', work / 'source.bc', '-o', work / 'noop.bc')
        assert (work / 'disabled.bc').read_bytes() == (work / 'noop.bc').read_bytes()
        print('disabled_noop PASS')
        forwarded_address_controls(work, plugin, env)
        static = LIST.replace('NATIVE_FUNCTION(native_read, native_read, KF_TRUSTED_ARGS)',
                              'NATIVE_STATIC_CALL(native_read, native_read, item, value, 0)')
        (work / 'set.def').write_text(static)
        run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'source.bc',
            '-disable-output', env=env)
        (work / 'set.def').write_text(LIST)
        print('static_call_schema PASS')
        (work / 'set.def').write_text('NATIVE_FUNCTION(source_alias, native_read, 0)\n')
        renamed = run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'source.bc',
                      '-o', work / 'renamed.bc', env=env)
        assert '"native_bodies":2' in renamed.stdout, renamed.stdout
        renamed_ir = run('llvm-dis', work / 'renamed.bc', '-o', '-').stdout
        assert re.search(r'declare .*@native_read\(.*section ".ksyms"', renamed_ir), renamed_ir
        assert re.search(r'define .*@native_bool\(', renamed_ir), renamed_ir
        (work / 'set.def').write_text(LIST)
        print('renamed_mapping_existing_native_definition PASS')
        (work / 'no-debug.ll').write_text('''target datalayout = "e-p:64:64"
declare i1 @native_bool(i32)
define i64 @caller(i32 %n) {
  %result = call i1 @native_bool(i32 %n)
  %wide = zext i1 %result to i64
  ret i64 %wide
}
''')
        run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'no-debug.ll',
            '-o', work / 'no-debug.bc', env=env)
        result = run('llc', '-mtriple=bpf', '-filetype=obj', work / 'no-debug.bc',
                     '-o', work / 'no-debug.o')
        assert 'ignoring debug info' not in result.stderr, result.stderr
        plain = btf_types(work / 'no-debug.o')
        assert any(t['kind'] == 12 and t['name'] == 'native_bool' and t['count'] == 2
                   for t in plain.values()), plain
        print('no_debug_input_extern_btf PASS')
        (work / 'fastcc.ll').write_text('''target datalayout = "e-p:64:64"
declare fastcc noundef zeroext i1 @native_bool(i32 noundef)
define fastcc i64 @caller(i32 noundef %n) {
  %result = call fastcc zeroext i1 @native_bool(i32 noundef %n) nounwind
  %wide = zext i1 %result to i64
  ret i64 %wide
}
''')
        run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'fastcc.ll',
            '-o', work / 'fastcc.bc', env=env)
        fast = run('llvm-dis', work / 'fastcc.bc', '-o', '-').stdout
        assert re.search(r'declare .*noundef zeroext i1 @native_bool\(i32 noundef\).*section ".ksyms"', fast), fast
        assert re.search(r'define fastcc i64 @caller\(i32 noundef %n\)', fast), fast
        assert re.search(r'%result = call zeroext i1 @native_bool\(i32 noundef %n\) #\d+', fast), fast
        assert 'nounwind' in fast, fast
        run('llc', '-mtriple=bpf', '-filetype=obj', work / 'fastcc.bc', '-o', work / 'fastcc.o')
        fast_relocations = run('llvm-readelf', '-r', work / 'fastcc.o').stdout
        assert re.search(r'R_BPF_64_32\s+[^\n]*\bnative_bool\b', fast_relocations), fast_relocations
        assert any(t['kind'] == 12 and t['name'] == 'native_bool' and t['count'] == 2
                   for t in btf_types(work / 'fastcc.o').values())
        print('fastcc_native_boundary_normalizes_only_callee_and_outgoing_call PASS')
        # Use hand-authored primitive declarations for negative ABI checks;
        # these controls do not claim source or kernel admission.
        for name, declaration in [('width', 'declare i64 @native_bool(i64)'),
                                  ('space', 'declare i64 @native_user(ptr addrspace(1))'),
                                  ('aggregate', 'declare {i64, i64} @native_read(ptr, i32)'),
                                  ('variadic', 'declare i64 @native_read(ptr, ...)')]:
            path = work / (name + '.ll')
            path.write_text('target datalayout = "e-p:64:64"\n' + declaration + '\n')
            failed = run('opt', plugin, '-passes=ebpfos-native-set', path, '-disable-output', env=env, good=False)
            assert 'source ABI differs' in failed.stderr, failed.stderr
            print(name + '_refusal PASS')
        (work / 'callsite.ll').write_text('''target datalayout = "e-p:64:64"
declare i1 @native_bool(i32)
define i1 @caller(i64 %n) {
  %result = call i1 @native_bool(i64 %n)
  ret i1 %result
}
''')
        failed = run('opt', plugin, '-passes=ebpfos-native-set', work / 'callsite.ll',
                     '-disable-output', env=env, good=False)
        assert 'callsite ABI differs' in failed.stderr, failed.stderr
        print('callsite_abi_refusal PASS')
        # A native declaration does not relocate its address into global
        # data. Preserve that initialization obligation; retention lists
        # alone have no runtime initializer to materialize.
        identity_prefix = 'target datalayout = "e-p:64:64"\ndeclare i1 @native_bool(i32)\n'
        for name, initializer in (
                ('pointer', '@slot = global ptr @native_bool'),
                ('aggregate', '@slot = global { i64, [1 x ptr] } { i64 7, [1 x ptr] [ptr @native_bool] }'),
                ('integer', '@slot = global i64 ptrtoint (ptr @native_bool to i64)')):
            path = work / ('native-initializer-' + name + '.ll')
            path.write_text(identity_prefix + initializer + '\n')
            # Source lowering may remove the last runtime use without importing
            # any other global. Keep its initializer as non-emitting evidence.
            run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-btf-types,verify', path,
                '-o', work / 'unused-initializer.bc', env=env)
            unused_ir = run('llvm-dis', work / 'unused-initializer.bc', '-o', '-').stdout
            assert re.search(r'^@slot = available_externally ', unused_ir, re.M), unused_ir
            assert '!ebpfos.percpu.initializer.witness' in unused_ir, unused_ir
            print('native_initializer_' + name + '_unused_witness PASS')
            # Explicit source retention keeps the emitted-data obligation.
            path.write_text(identity_prefix + initializer + '\n' +
                '@llvm.used = appending global [1 x ptr] [ptr @slot], section "llvm.metadata"\n')
            failed = run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-btf-types', path,
                         '-disable-output', env=env, good=False)
            assert 'unmaterialized native function address in global initializer slot' in failed.stderr, failed.stderr
            print('native_initializer_' + name + '_refusal PASS')
            # Unresolved callable bindings retain the same stored-value
            # obligation even though their source function is a declaration.
            binding_path = work / ('binding-initializer-' + name + '.ll')
            binding_path.write_text(identity_prefix + initializer +
                '\ndefine i1 @caller(i32 %n) {\n' +
                '  %r = call i1 @native_bool(i32 %n), !ebpfos.binding !0\n' +
                '  ret i1 %r\n}\n' +
                '\n!0 = !{i32 0, i32 0, !"key", !1}\n!1 = !{}\n')
            result = run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-native-set,verify',
                         binding_path, '-o', work / 'binding-initializer.bc', env=env)
            ir = run('llvm-dis', work / 'binding-initializer.bc', '-o', '-').stdout
            assert 'section ".ksyms"' not in ir and '!ebpfos.native.entry' not in ir, ir
            assert '"ebpfos.native.pending-initializer"="native_bool"' in ir, ir
            assert 'native_deferred_initializers' in result.stdout, result.stdout
            print('binding_initializer_' + name + '_declaration_deferred PASS')
            # A static-call registration also retains that obligation when
            # extraction leaves only the declaration and stored source value.
            static_list = work / 'static-initializer.def'
            static_list.write_text(LIST.replace(
                'NATIVE_FUNCTION(native_bool, native_bool, 0)',
                'NATIVE_STATIC_CALL(native_bool, native_bool, BTF_FUNC, native_bool, 0)'))
            static_env = {**env, 'EBPFOS_NATIVE_SET': str(static_list)}
            run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-native-set,verify',
                path, '-o', work / 'static-initializer.bc', env=static_env)
            ir = run('llvm-dis', work / 'static-initializer.bc', '-o', '-').stdout
            assert 'section ".ksyms"' not in ir and '!ebpfos.native.entry' not in ir, ir
            assert '"ebpfos.native.pending-initializer"="native_bool"' in ir, ir
            print('static_initializer_' + name + '_declaration_deferred PASS')
        for name, initializers in (
                ('chain', '@slot = global ptr @native_bool\n@outer = global ptr @slot\n'),
                ('cycle', '@slot = global {ptr, ptr} {ptr @native_bool, ptr @outer}\n@outer = global ptr @slot\n@root = global ptr @outer\n')):
            path = work / ('witness-' + name + '.ll')
            path.write_text(identity_prefix + initializers)
            run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-btf-types,verify', path,
                '-o', work / 'witness-graph.bc', env=env)
            witness_ir = run('llvm-dis', work / 'witness-graph.bc', '-o', '-').stdout
            for symbol in ('slot', 'outer'):
                assert re.search(r'^@' + symbol + r' = available_externally ', witness_ir, re.M), witness_ir
            print('native_initializer_' + name + '_non_emitting_graph PASS')
            if name == 'cycle':
                path.write_text(identity_prefix + initializers.replace('@root = global ptr @outer\n', ''))
                failed = run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-btf-types,verify', path,
                             '-disable-output', env=env, good=False)
                assert 'unmaterialized native function address in global initializer slot' in failed.stderr, failed.stderr
                print('native_initializer_unmarked_cycle_refusal PASS')
            for use_name, use in (
                    ('retained', '@llvm.used = appending global [1 x ptr] [ptr @outer], section "llvm.metadata"\n'),
                    ('loaded', 'define ptr @read_outer() { %p = load ptr, ptr @outer\nret ptr %p }\n')):
                path.write_text(identity_prefix + initializers + use)
                failed = run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-btf-types,verify', path,
                             '-disable-output', env=env, good=False)
                assert 'unmaterialized native function address in global initializer slot' in failed.stderr, failed.stderr
                print('native_initializer_' + name + '_' + use_name + '_refusal PASS')
        for name in ('llvm.used', 'llvm.compiler.used'):
            path = work / ('native-retention-' + name + '.ll')
            path.write_text(identity_prefix + '@' + name +
                            ' = appending global [1 x ptr] [ptr @native_bool], section "llvm.metadata"\n')
            run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-btf-types,verify', path,
                '-disable-output', env=env)
            print('native_initializer_' + name + '_retention PASS')
        # A source-defined callback stays in the compiled source graph until
        # its stored value is represented. Repeated passes and source-unit
        # extraction must not turn that pending value into a native address.
        (work / 'pending-set.def').write_text('''
NATIVE_FUNCTION(native_bool, native_bool, 0)
NATIVE_COUNT_MAX(native_bool, 0, CONTROL_COUNT)
NATIVE_ALIAS(native_alias, native_bool)
''')
        pending_env = {**env, 'EBPFOS_NATIVE_SET': str(work / 'pending-set.def')}
        (work / 'pending.c').write_text('''
__attribute__((noinline)) _Bool native_bool(unsigned n) { return n != 0; }
__attribute__((noinline)) _Bool native_alias(unsigned n) { return n == 0; }
_Bool (*const pending_slot)(unsigned) = native_alias;
_Bool pending_caller(unsigned n) { return pending_slot(n) ^ native_bool(n); }
''')
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'pending.c', '-o', work / 'pending.bc')
        for name, passes in [('first', 'ebpfos-native-set'),
                             ('repeat', 'ebpfos-native-set,ebpfos-native-set')]:
            result = run('opt', plugin, '-passes=' + passes + ',verify', work / 'pending.bc',
                         '-o', work / ('pending-' + name + '.bc'), env=pending_env)
            ir = run('llvm-dis', work / ('pending-' + name + '.bc'), '-o', '-').stdout
            assert '"native_deferred_initializers":2' in result.stdout, result.stdout
            assert 'ptr @native_alias' in ir and 'section ".ksyms"' not in ir, ir
            assert re.search(r'define .*@native_bool\(', ir) and re.search(r'define .*@native_alias\(', ir), ir
            assert '"ebpfos.native.pending-initializer"="native_bool"' in ir, ir
            assert '!ebpfos.native.entry' not in ir, ir
            print('native_initializer_source_alias_group_' + name + ' PASS')
        # Cutting just the callee body mirrors WK's ordinary unresolved source
        # declaration. Keep the compiler's deferral attribute, not a ksym flag.
        run('llvm-extract', '--delete', '--func=native_alias', work / 'pending-first.bc',
            '-o', work / 'pending-cut-source.bc')
        run('opt', plugin, '-passes=ebpfos-native-set,ebpfos-btf-types,verify', work / 'pending-cut-source.bc',
            '-o', work / 'pending-cut.bc', env=pending_env)
        cut_ir = run('llvm-dis', work / 'pending-cut.bc', '-o', '-').stdout
        assert 'section ".ksyms"' not in cut_ir and 'ptr @native_alias' in cut_ir
        print('native_initializer_source_declaration_transport PASS')
        # An already materialized callable value no longer postpones its call
        # import. Removing this diagnostic slot supplies no execution credit.
        run('llvm-extract', '--delete', '--glob=pending_slot', work / 'pending-first.bc',
            '-o', work / 'pending-ready-source.bc')
        run('opt', plugin, '-passes=ebpfos-native-set,verify', work / 'pending-ready-source.bc',
            '-o', work / 'pending-ready.bc', env=pending_env)
        ready_ir = run('llvm-dis', work / 'pending-ready.bc', '-o', '-').stdout
        assert re.search(r'declare .*@native_bool\(.*section ".ksyms"', ready_ir), ready_ir
        assert '"ebpfos.native.pending-initializer"' not in ready_ir
        print('native_initializer_materialized_call_import PASS')
        for name, source, expected in [
                ('fastcc_width', 'declare fastcc i1 @native_bool(i64)', 'source ABI differs'),
                ('target_convention', 'declare x86_fastcallcc i1 @native_bool(i32)', 'source ABI differs'),
                ('fastcc_byval', 'declare fastcc i64 @native_user(ptr byval(i8))', 'source ABI differs'),
                ('fastcc_inreg', 'declare fastcc i64 @native_user(ptr inreg)', 'source ABI differs'),
                ('fastcc_address', 'declare fastcc i1 @native_bool(i32)\n@slot = global ptr @native_bool', 'address-taken'),
                ('fastcc_musttail', '''declare fastcc i1 @native_bool(i32)
define fastcc i1 @caller(i32 %n) {
  %result = musttail call fastcc i1 @native_bool(i32 %n)
  ret i1 %result
}''', 'callsite ABI differs'),
                ('fastcc_call_convention', '''declare fastcc i1 @native_bool(i32)
define i1 @caller(i32 %n) {
  %result = call i1 @native_bool(i32 %n)
  ret i1 %result
}''', 'callsite ABI differs')]:
            (work / (name + '.ll')).write_text('target datalayout = "e-p:64:64"\n' + source + '\n')
            failed = run('opt', plugin, '-passes=ebpfos-native-set', work / (name + '.ll'),
                         '-disable-output', env=env, good=False)
            assert expected in failed.stderr, failed.stderr
            print(name + '_refusal PASS')
        for name, declaration in [('missing_tag', LIST.replace('arg:untrusted', 'arg:nonnull')),
                                  ('missing_user', LIST.replace('"user"', '"absent"')),
                                  ('sentinel', LIST.replace('CHOICE_COUNT', 'ABSENT')),
                                  ('missing_function', LIST.replace('native_bool, native_bool', 'native_bool, absent')),
                                  ('grammar', LIST + '\nunsupported(native_read)')]:
            (work / 'set.def').write_text(declaration)
            failed = run('opt', plugin, '-passes=ebpfos-native-set', work / 'source.bc',
                         '-disable-output', env=env, good=False)
            assert 'native set' in failed.stderr or 'native-set' in failed.stderr, failed.stderr
            print(name + '_refusal PASS')


if __name__ == '__main__':
    main()
