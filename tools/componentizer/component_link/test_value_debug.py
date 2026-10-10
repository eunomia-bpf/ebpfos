#!/usr/bin/env python3
"""Register descriptions for C integer wrappers; WK owns admission counts."""
import argparse
import csv
import json
import re
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('plugin', 'packet_plugin', 'linker', 'out'):
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    parser.add_argument('--units', type=Path)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []
    def run(label, argv, failure=False):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append({'label': label, 'argv': argv, 'rc': result.returncode})
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            symbol = failure if isinstance(failure, str) else 'shared'
            assert result.returncode and ('component unit source type mismatch: ' + symbol) in result.stderr
        else:
            result.check_returncode()
        return result.stdout
    lower = ['opt-18', '-mtriple=bpf', '-load-pass-plugin=' + str(a.plugin.resolve()),
             '-passes=ebpfos-abi-debug,verify']
    source = a.out / 'source.c'
    source.write_text('''typedef unsigned long long u64;
struct word { u64 bits; };
struct nested { struct word inner; };
struct word word(struct word x) { x.bits ^= 0x9e3779b97f4a7c15ULL; return x; }
u64 wide(struct nested a, u64 b, u64 c, u64 d, u64 e, u64 f, u64 g) { return a.inner.bits+b+c+d+e+f+g; }
struct pointer { u64 *value; };
struct pointer pointer(struct pointer p) { return p; }
struct padded { unsigned char x; } __attribute__((aligned(8)));
u64 padded(struct padded x) { return x.x; }
union alternative { u64 bits; double number; };
u64 alternative(union alternative x) { return x.bits; }
struct bitfield { u64 value:7; };
u64 bitfield(struct bitfield x) { return x.value; }
struct format { unsigned char flags, base; short precision; int width; };
struct format format(struct format x) { x.width += x.precision; x.flags ^= x.base; return x; }
struct pair { unsigned short first, second; };
unsigned pair(struct pair x) { return x.first*17U+x.second; }
struct grouped { struct pair pair; int bias; };
u64 grouped(struct grouped x) { return x.pair.first+x.pair.second+(u64)x.bias; }
struct interior_padding { unsigned char first; unsigned second; };
u64 interior_padding(struct interior_padding x) { return x.first+x.second; }
struct float_record { float first; unsigned second; };
u64 float_record(struct float_record x) { return x.second; }
struct pointer_record { unsigned *pointer; unsigned count; };
u64 pointer_record(struct pointer_record x) { return (u64)x.pointer+x.count; }
''')
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', a.out / 'source.bc'])
    before = run('before-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    run('lower', [*lower, a.out / 'source.bc', '-o', a.out / 'fixed.bc'])
    after = run('after-ir', ['llvm-dis-18', a.out / 'fixed.bc', '-o', '-'])
    assert 'scalar_value_abi word values=2' in (a.out / 'lower.log').read_text()
    assert 'scalar_value_abi wide values=1' in (a.out / 'lower.log').read_text()
    for name, count in (('format', 2), ('pair', 1), ('grouped', 1),
                        ('bitfield', 1), ('interior_padding', 1)):
        assert f'scalar_value_abi {name} values={count}' in (a.out / 'lower.log').read_text()
    assert '__ebpfos_record_bits' in after
    for excluded in ('pointer', 'padded', 'alternative', 'float_record', 'pointer_record'):
        assert 'scalar_value_abi ' + excluded + ' ' not in (a.out / 'lower.log').read_text()
    assert 'ebpfos.source.value-abi' in after and 'ebpfos_value_arg1' in after
    assert 'arg:trusted' not in after and 'arg:nonnull' not in after
    # The transformation changes descriptions only, never function types,
    # arithmetic, loads or stores. Debug-variable bindings can be remapped.
    instructions = lambda text: [re.sub(r'[, ]+![\w.-]+ !\d+', '', line).rstrip(', ') for line in text.splitlines()
        if (line.startswith('define ') or line.startswith('  ')) and '@llvm.dbg.' not in line]
    assert instructions(before) == instructions(after)
    # Reject forged descriptions of a packed integer value: every source bit
    # and every source annotation still belongs to the logical record.
    for name, text in [
        ('overlap', re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "base"[^\n]*)offset: 8', r'\1offset: 0', before)),
        ('gap', re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "base"[^\n]*)offset: 8', r'\1offset: 16', before)),
        ('outside_word', re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "width"[^\n]*)offset: 32', r'\1offset: 64', before)),
        ('member_width', re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "precision"[^\n]*)size: 16', r'\1size: 8', before)),
        ('member_annotation', re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "base"[^\n]*)(\))', r'\1, annotations: !9999\2', before) + '\n!9999 = !{!9998}\n!9998 = !{!"btf_decl_tag", !"owned"}\n'),
        ('record_annotation', re.sub(r'(!DICompositeType\(tag: DW_TAG_structure_type, name: "format"[^\n]*)(\))', r'\1, annotations: !9999\2', before) + '\n!9999 = !{!9998}\n!9998 = !{!"btf_decl_tag", !"owned"}\n'),
    ]:
        path = a.out / ('record-' + name + '.ll'); path.write_text(text)
        assert text != before
        run('record-' + name, [*lower, path, '-o', a.out / ('record-' + name + '.bc')])
        assert 'scalar_value_abi format ' not in (a.out / ('record-' + name + '.log')).read_text()
    run('repeat', [*lower, a.out / 'fixed.bc', '-o', a.out / 'twice.bc'])
    twice = run('twice-ir', ['llvm-dis-18', a.out / 'twice.bc', '-o', '-'])
    assert after.splitlines()[1:] == twice.splitlines()[1:]
    run('native-before', ['opt-18', '-passes=verify', a.out / 'source.bc', '-o', a.out / 'native-before.bc'])
    run('native-after', ['opt-18', '-mtriple=x86_64-unknown-linux-gnu', '-load-pass-plugin=' + str(a.plugin.resolve()),
        '-passes=ebpfos-abi-debug,verify', a.out / 'source.bc', '-o', a.out / 'native-after.bc'])
    assert 'scalar_value_abi' not in (a.out / 'native-after.log').read_text()
    packet = ['opt-18', '-load-pass-plugin=' + str(a.packet_plugin.resolve()),
              '-passes=ebpfos-scalar-arg-packets,verify']
    run('pack-wide', [*packet, a.out / 'fixed.bc', '-o', a.out / 'packed.bc'])
    packed = run('packed-ir', ['llvm-dis-18', a.out / 'packed.bc', '-o', '-'])
    wide = next(line for line in packed.splitlines() if line.startswith('define ') and '@wide(' in line)
    assert 'ebpfos.source.value-abi' in wide and 'scalar_tail' in wide
    run('object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out / 'packed.bc', '-o', a.out / 'fixed.o'])
    # Independently parsed units share an i64 physical ABI after coercion, but
    # the original wrapper record must still agree. Exercise the real linker.
    (a.out / 'members').write_text('caller\nshared\n')
    caller = a.out / 'caller.c'
    caller.write_text('struct word { unsigned long long bits; }; extern unsigned long long shared(struct word); unsigned long long caller(unsigned long long x) { struct word v={x}; return shared(v); }\n')
    run('caller-source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c', caller, '-o', a.out / 'caller-source.bc'])
    run('caller', [*lower, a.out / 'caller-source.bc', '-o', a.out / 'caller.bc'])
    for name, field in (('matching', 'bits'), ('mismatch', 'other')):
        callee = a.out / (name + '.c')
        callee.write_text('struct word { unsigned long long ' + field + '; }; unsigned long long shared(struct word x) { return x.' + field + '; }\n')
        run(name + '-source', ['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c', callee, '-o', a.out / (name + '-source.bc')])
        run(name, [*lower, a.out / (name + '-source.bc'), '-o', a.out / (name + '.bc')])
        (a.out / 'units.tsv').write_text('function\tunit\ncaller\tcaller.bc\nshared\t' + name + '.bc\n')
        run(name + '-link', [a.linker.resolve(), '--members', (a.out / 'members').resolve(),
            '--units', (a.out / 'units.tsv').resolve(), '--out', (a.out / (name + '-linked.bc')).resolve(),
            '--graph', (a.out / (name + '-graph.tsv')).resolve()], failure=name == 'mismatch')
    # Multi-field records also retain their complete logical layout, even
    # though both independently parsed interfaces now use the same i64 bits.
    layout = 'struct format { unsigned char flags, base; short precision; int width; }; '
    caller.write_text(layout + 'extern unsigned long long shared(struct format); unsigned long long caller(unsigned long long x) { struct format v={(unsigned char)x, 16, (short)x, (int)x}; return shared(v); }\n')
    run('record-caller-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', caller, '-o', a.out / 'record-caller-source.bc'])
    run('record-caller', [*lower, a.out / 'record-caller-source.bc', '-o', a.out / 'record-caller.bc'])
    for name in ('matching', 'mismatch'):
        callee = a.out / ('record-' + name + '.c')
        callee.write_text((layout if name == 'matching' else layout.replace('flags, base', 'flags, other')) + 'unsigned long long shared(struct format x) { return x.flags+x.width; }\n')
        run('record-' + name + '-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', callee, '-o', a.out / ('record-' + name + '-source.bc')])
        run('record-' + name, [*lower, a.out / ('record-' + name + '-source.bc'), '-o', a.out / ('record-' + name + '.bc')])
        (a.out / 'units.tsv').write_text('function\tunit\ncaller\trecord-caller.bc\nshared\trecord-' + name + '.bc\n')
        run('record-' + name + '-link', [a.linker.resolve(), '--members', (a.out / 'members').resolve(),
            '--units', (a.out / 'units.tsv').resolve(), '--out', (a.out / ('record-' + name + '-linked.bc')).resolve(),
            '--graph', (a.out / ('record-' + name + '-graph.tsv')).resolve()], failure=name == 'mismatch')
    # A source record contributes two real register values, not one opaque
    # record formal. The exact pointer field retains its source pointee type.
    fragment = a.out / 'fragment-control.c'
    fragment.write_text('''typedef unsigned long long u64;
struct view { const u64 *pointer; u64 bias; };
struct input { u64 argument[5], result; };
__attribute__((noinline))
u64 six_with_record(struct view v, u64 a, u64 b, u64 c, u64 d) {
  if (!v.pointer) return v.bias + a;
  return *v.pointer*17 + v.bias*31 + a*37 + b*67 + c*127 + d*8191;
}
__attribute__((section("syscall"), noinline))
int __v_scalar_driver(struct input *p) {
  u64 value = p->argument[2] ^ p->argument[4];
  volatile u64 *words = p->argument;
  if (words[0] & 8) {
    struct view v = {&value, words[1]};
    p->result = six_with_record(v, words[0], words[2], words[3], words[4]);
  } else {
    struct view v = {0, words[1]};
    p->result = six_with_record(v, words[0], words[2], words[3], words[4]);
  }
  return 0;
}
char __v_license[] __attribute__((section("license"), used)) = "GPL";
''')
    run('fragment-source', ['clang-18', '-O2', '-g', '-fno-delete-null-pointer-checks',
        '-emit-llvm', '-c', fragment, '-o', a.out / 'fragment-source.bc'])
    original = run('fragment-original-ir', ['llvm-dis-18', a.out / 'fragment-source.bc', '-o', '-'])
    assert 'DW_OP_LLVM_fragment, 0, 64' in original and 'DW_OP_LLVM_fragment, 64, 64' in original
    run('fragment-lower', [*lower, a.out / 'fragment-source.bc', '-o', a.out / 'fragment-fixed.bc'])
    revised = run('fragment-revised-ir', ['llvm-dis-18', a.out / 'fragment-fixed.bc', '-o', '-'])
    assert 'fragment_value_abi six_with_record arguments=6' in (a.out / 'fragment-lower.log').read_text()
    assert 'ebpfos_field_arg1' in revised and 'ebpfos.source.value-abi' in revised
    assert instructions(original) == instructions(revised)
    run('fragment-pack', [*packet, a.out / 'fragment-fixed.bc', '-o', a.out / 'fragment-packed.bc'])
    run('fragment-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.out / 'fragment-packed.bc', '-o', a.out / 'fragment.o'])
    run('fragment-repeat', [*lower, a.out / 'fragment-fixed.bc', '-o', a.out / 'fragment-twice.bc'])
    assert (a.out / 'fragment-fixed.bc').read_bytes() == (a.out / 'fragment-twice.bc').read_bytes()
    # The observed failures include fragments that overlap, cut through a
    # field, leave a field unbound, or assert a different source field type.
    for name, text in [
        ('overlap', original.replace('DW_OP_LLVM_fragment, 64, 64', 'DW_OP_LLVM_fragment, 0, 64')),
        ('partial', original.replace('DW_OP_LLVM_fragment, 64, 64', 'DW_OP_LLVM_fragment, 64, 32')),
        ('missing', original.replace('metadata i64 %1,', 'metadata i64 undef,')),
        ('union', original.replace('tag: DW_TAG_structure_type, name: "view"', 'tag: DW_TAG_union_type, name: "view"')),
        ('padding', original.replace('DW_OP_LLVM_fragment, 64, 64', 'DW_OP_LLVM_fragment, 96, 64')),
        ('bitfield', re.sub(r'(!DIDerivedType\(tag: DW_TAG_member, name: "bias"[^\n]*)(\))', r'\1, flags: DIFlagBitField\2', original)),
        ('annotated', re.sub(r'(!DILocalVariable\(name: "v", arg: 1[^\n]*)(\))', r'\1, annotations: !9999\2', original) + '\n!9999 = !{!9998}\n!9998 = !{!"btf_decl_tag", !"arg:trusted"}\n'),
    ]:
        source = a.out / ('fragment-' + name + '.ll'); source.write_text(text)
        run('fragment-' + name, [*lower, source, '-o', a.out / ('fragment-' + name + '.bc')])
        assert 'fragment_value_abi six_with_record' not in (a.out / ('fragment-' + name + '.log')).read_text()
    if a.units:
        run('fragment-prepare', [a.units.resolve(), '--input', a.out / 'fragment-source.bc',
            '--out', a.out / 'fragment-prepared', '--prepare'])
        run('fragment-extract', [a.units.resolve(), '--input', a.out / 'fragment-prepared/linked.bc',
            '--out', a.out / 'fragment-units'])
        rows = list(csv.DictReader((a.out / 'fragment-units/functions-0.tsv').open(), delimiter='\t'))
        ids = {row['function']: row['id'] for row in rows}
        (a.out / 'fragment-members').write_text('__v_scalar_driver\nsix_with_record\n')
        for name in ('__v_scalar_driver', 'six_with_record'):
            unit = a.out / 'fragment-units' / (ids[name] + '.bc')
            run('fragment-unit-' + name, [*lower, unit, '-o', a.out / (name + '-abi.bc')])
            run('fragment-packed-' + name, [*packet, a.out / (name + '-abi.bc'), '-o', a.out / (name + '-packed.bc')])
        callee = run('fragment-callee-ir', ['llvm-dis-18', a.out / 'six_with_record-packed.bc', '-o', '-'])
        assert 'ebpfos.source.value-abi' in callee
        for name in ('matching', 'mismatch'):
            path = a.out / ('fragment-callee-' + name + '.ll')
            path.write_text(callee if name == 'matching' else callee.replace('name: "pointer"', 'name: "other"'))
            run('fragment-callee-' + name, ['opt-18', '-passes=verify', path, '-o', a.out / ('fragment-callee-' + name + '.bc')])
            (a.out / 'fragment-units.tsv').write_text('function\tunit\n__v_scalar_driver\t__v_scalar_driver-packed.bc\nsix_with_record\tfragment-callee-' + name + '.bc\n')
            argv = [a.linker.resolve(), '--members', (a.out / 'fragment-members').resolve(),
                '--units', (a.out / 'fragment-units.tsv').resolve(), '--out', (a.out / ('fragment-linked-' + name + '.bc')).resolve(),
                '--graph', (a.out / ('fragment-graph-' + name + '.tsv')).resolve()]
            run('fragment-link-' + name, argv, failure='six_with_record' if name == 'mismatch' else False)
    summary = {'fragment_source_fields': True, 'fragment_exclusions': 7,
        'fragment_body_unchanged': True, 'fragment_linker_layout_check': bool(a.units),
        'integer_wrapper_register_types': True, 'nested_wrapper': True,
        'complete_integer_record_register_types': True, 'record_exclusions': 5,
        'return_and_argument_descriptions': True, 'body_unchanged': True,
        'pointer_float_exclusions_and_integer_padding_bitfields': True, 'idempotent': True,
        'source_layout_preserved_through_argument_packing': True,
        'typed_linker_refuses_erased_record_mismatch': True, 'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))

if __name__ == '__main__':
    main()
