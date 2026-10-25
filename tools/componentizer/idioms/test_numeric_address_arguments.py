#!/usr/bin/env python3
"""Small numeric-only pointer signatures retain their extracted word ABI."""
import argparse
import csv
import ctypes
import json
import re
import subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
struct record { word prefix, member; };
static volatile word table[8];
extern void unknown(const void *);
__attribute__((noinline)) word hash(const void *p, const void *base, word salt) {
    word index = (((word)p - (word)base) >> 3) ^ salt;
    return table[index & 7] + (p == base);
}
__attribute__((noinline)) word member(const word *p, const void *base) {
    const char *owner = (const char *)p - __builtin_offsetof(struct record, member);
    return (word)owner - (word)base + (owner == base);
}
word equal(const void *p, const void *q) { return p == q; }
word caller(const void *p, const void *base, word salt) { return hash(p, base, salt); }
word read(const word *p) { return *p; }
word write(word *p, word n) { *p = n; return n; }
word rebuild(const void *p) { return *(const word *)((word)p | 8); }
word escape(const void *p) { unknown(p); return (word)p; }
word store(const void *p, const void **out) { *out=p; return 0; }
struct observations { word start, end; void *opaque; };
struct nested_observations { word prefix; struct observations fields; };
struct qualified_observations { const word start; word end; };
union mixed_observation { word start; void *opaque; };
__attribute__((noinline)) void record_bits(const void *p, word size, struct observations *out) {
    out->start=(word)p; out->end=(word)p+size;
}
__attribute__((noinline)) void nested_bits(const void *p, struct nested_observations *out) {
    out->fields.end=(word)p;
}
void pointer_field_bits(const void *p, struct observations *out) { *(word *)&out->opaque=(word)p; }
void padding_bits(const void *p, struct { unsigned char n; word end; } *out) { *(unsigned *)((char *)out+4)=(unsigned)(word)p; }
void partial_field_bits(const void *p, struct observations *out) { *(unsigned *)&out->start=(unsigned)(word)p; }
void const_field_bits(const void *p, struct qualified_observations *out) { *(word *)&out->start=(word)p; }
void union_pointer_bits(const void *p, union mixed_observation *out) { out->start=(word)p; }
void atomic_field_bits(const void *p, struct observations *out) { __atomic_store_n(&out->start,(word)p,__ATOMIC_RELAXED); }
void rebuilt_record_bits(const void *p, struct observations *out) { out->start=(word)p; *(word *)((word)p|8)=1; }
struct bit_observation { word start:8; };
struct tagged_observation { word start __attribute__((btf_decl_tag("owner"))); };
struct array_observation { word cells[2]; void *opaque; };
__attribute__((noinline)) void array_bits(const void *p, struct array_observation *out) { out->cells[1]=(word)p; }
void bitfield_bits(const void *p, struct bit_observation *out) { out->start=(word)p; }
void tagged_field_bits(const void *p, struct tagged_observation *out) { out->start=(word)p; }
volatile word numeric_effects;
__attribute__((noinline)) word numeric_produce(word bits) { numeric_effects++; return bits; }
word record_view(word bits, word size, word sentinel, unsigned which) {
    struct observations out = { 123, 456, (void *)sentinel };
    numeric_effects=0;
    record_bits((const void *)numeric_produce(bits),size,&out);
    if(which==0) return out.start;
    if(which==1) return out.end;
    if(which==2) return (word)out.opaque;
    return numeric_effects;
}
word owned(const void *p __attribute__((btf_decl_tag("arg:nonnull")))) { return (word)p; }
'''


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('units', 'plugin', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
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

    (a.out / 'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O1', '-g',
                   '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    run('prepare', [a.units.resolve(), '--prepare', '--input', a.out / 'source.bc',
                    '--out', a.out / 'prepared'])
    text = run('prepared-ir', ['llvm-dis-18', a.out / 'prepared/linked.bc', '-o', '-'])
    # Current storage ABIs include unowned pointer copies and mutable numeric
    # bytes (including padding/partial integer storage units). These preserve
    # bits, not pointee authority. Mixed pointer fields still need their exact
    # declared representation; the new stack-field rule is stricter too.
    positive = ('hash', 'member', 'equal', 'record_bits', 'nested_bits', 'array_bits',
                'store', 'padding_bits', 'partial_field_bits', 'bitfield_bits')
    excluded = ('read', 'write', 'rebuild', 'escape', 'owned',
                'pointer_field_bits',
                'const_field_bits', 'union_pointer_bits', 'atomic_field_bits',
                'rebuilt_record_bits', 'tagged_field_bits')
    for name in (*positive, *excluded):
        header = next(line for line in text.splitlines()
                      if line.startswith('define ') and '@' + name + '(' in line)
        assert ('"ebpfos.address.value"="i64"' in header) == (name in positive), header
    run('instructions', ['llvm-diff-18', a.out / 'source.bc', a.out / 'prepared/linked.bc'])
    run('extract', [a.units.resolve(), '--input', a.out / 'prepared/linked.bc',
                    '--out', a.out / 'units'])
    rows = list(csv.DictReader((a.out / 'units/functions-0.tsv').open(), delimiter='\t'))
    opt = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
           '-passes=ebpfos-scalar-arg-packets,verify']
    for name in (*positive, 'caller'):
        row = next(row for row in rows if row['function'] == name)
        output = a.out / (name + '.bc')
        run(name, [*opt, a.out / 'units' / (row['id'] + '.bc'), '-o', output])
        lowered = run(name + '-ir', ['llvm-dis-18', output, '-o', '-'])
        kind = 'declare ' if name == 'caller' else 'define '
        target = 'hash' if name == 'caller' else name
        header = next(line for line in lowered.splitlines()
                      if line.startswith(kind) and '@' + target + '(' in line)
        assert 'ebpfos.source.value-abi' in header and 'ptr nocapture readonly' in header, header
        assert 'icmp eq ptr %scalar_tail, null' in lowered or kind == 'declare ', lowered
        assert '__ebpfos_read_' not in lowered, lowered
        run(name + '-repeat', [*opt, output, '-o', a.out / (name + '-twice.bc')])
        assert output.read_bytes() == (a.out / (name + '-twice.bc')).read_bytes()
    # Definitions recheck stale preparation rather than trusting the descriptor.
    body = re.search(r'^define[^\n]*@equal\(.*?^}', text, re.M | re.S).group()
    changed_body = body.replace('  ret i64 ', '  store volatile i8 1, ptr %0\n  ret i64 ')
    assert changed_body != body
    (a.out / 'changed.ll').write_text(text.replace(body, changed_body))
    run('changed', [*opt, a.out / 'changed.ll', '-o', a.out / 'changed.bc'])
    changed = run('changed-ir', ['llvm-dis-18', a.out / 'changed.bc', '-o', '-'])
    header = next(line for line in changed.splitlines()
                  if line.startswith('define ') and '@equal(' in line)
    assert re.search(r'@equal\(ptr[^,]* %0,', header), header
    # A prepared numeric descriptor cannot bless a later pointer-field store.
    record_body = re.search(r'^define[^\n]*@record_bits\(.*?^}', text, re.M | re.S).group()
    pointer_store = record_body.replace('  store i64 %4, ptr %2,',
        '  %pointer.slot = getelementptr inbounds %struct.observations, ptr %2, i64 0, i32 2\n'
        '  store i64 %4, ptr %pointer.slot,')
    assert pointer_store != record_body
    (a.out / 'changed-record.ll').write_text(text.replace(record_body,pointer_store))
    run('changed-record', [*opt, a.out / 'changed-record.ll', '-o', a.out / 'changed-record.bc'])
    changed_record = run('changed-record-ir', ['llvm-dis-18', a.out / 'changed-record.bc', '-o', '-'])
    header = next(line for line in changed_record.splitlines()
                  if line.startswith('define ') and '@record_bits(' in line)
    assert '%scalar_tail' not in header and re.search(r'@record_bits\(ptr[^,]* %0,',header), header
    # A GEP from null reconstructs an address; it is not an independent table.
    rebuilt_body = body.replace('  ret i64 ',
        '  %bits = ptrtoint ptr %0 to i64\n'
        '  %rebuilt = getelementptr i8, ptr null, i64 %bits\n'
        '  store volatile i8 1, ptr %rebuilt\n  ret i64 ')
    (a.out / 'rebuilt-index.ll').write_text(text.replace(body, rebuilt_body))
    run('rebuilt-index', [*opt, a.out / 'rebuilt-index.ll', '-o', a.out / 'rebuilt-index.bc'])
    rebuilt = run('rebuilt-index-ir', ['llvm-dis-18', a.out / 'rebuilt-index.bc', '-o', '-'])
    header = next(line for line in rebuilt.splitlines()
                  if line.startswith('define ') and '@equal(' in line)
    assert re.search(r'@equal\(ptr[^,]* %0,', header), header
    # An erased observation keeps the prepared slot to match declarations.
    erased_body = re.sub(r'\n  %[0-9]+ = (?:icmp|zext)[^\n]*', '', body)
    erased_body = re.sub(r'ret i64 %[0-9]+', 'ret i64 0', erased_body)
    (a.out / 'erased.ll').write_text(text.replace(body, erased_body))
    run('erased', [*opt, a.out / 'erased.ll', '-o', a.out / 'erased.bc'])
    erased = run('erased-ir', ['llvm-dis-18', a.out / 'erased.bc', '-o', '-'])
    header = next(line for line in erased.splitlines()
                  if line.startswith('define ') and '@equal(' in line)
    assert '%scalar_tail' in header and '__ebpfos_unused_argument' not in erased, header
    # Execute unchanged public word wrappers around the altered private ABI.
    # Compare each stored field, the untouched pointer bits and producer count.
    run('host-lower', [*opt, a.out / 'prepared/linked.bc', '-o', a.out / 'host-fixed.bc'])
    libraries = []
    for variant, bc in (('before', a.out / 'source.bc'), ('after', a.out / 'host-fixed.bc')):
        ir = run(variant + '-host-ir', ['llvm-dis-18', bc, '-o', '-'])
        ir = re.sub(r'target datalayout = .*\n', '', ir)
        ir = ir.replace('target triple = "bpf"', 'target triple = "x86_64-pc-linux-gnu"')
        ir = re.sub(r'\"(?:target-cpu|target-features|tune-cpu)\"=\"[^\"]*\"', '', ir)
        ir = re.sub(r'^declare[^\n]*@unknown\([^\n]*',
                    'define void @unknown(ptr %p) { ret void }', ir, flags=re.M)
        (a.out / (variant + '-host.ll')).write_text(ir)
        run(variant + '-host', ['clang-18', '-O1', '-shared', '-fPIC',
                               a.out / (variant + '-host.ll'), '-o', a.out / (variant + '-host.so')])
        lib = ctypes.CDLL(str((a.out / (variant + '-host.so')).resolve()))
        lib.record_view.argtypes = [ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_uint]
        lib.record_view.restype = ctypes.c_ulong
        libraries.append(lib)
    pairs = 0
    mask = (1 << 64) - 1
    for bits in (0, 1, 7, 255, (1 << 32) - 1, 1 << 32, 1 << 63, mask):
        for size in (0, 1, 7, 1 << 32, mask):
            for sentinel in (0, 0x123456, mask):
                expected = (bits, (bits + size) & mask, sentinel, 1)
                for which in range(4):
                    values = [lib.record_view(bits,size,sentinel,which) for lib in libraries]
                    assert values == [expected[which]] * 2, (bits,size,sentinel,which,values)
                    pairs += 1
    summary = dict(numeric_profiles=list(positive), excluded_profiles=list(excluded),
                   extracted_declaration_abi_retained=True, definitions_rechecked=True,
                   instructions_preserved=True, no_read_authority_added=True,
                   changed_pointer_field_descriptor_rechecked=True,
                   host_field_and_effect_pairs=pairs, host_differences=0,
                   stock_admission_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
