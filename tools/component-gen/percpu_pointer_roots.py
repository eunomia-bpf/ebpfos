"""Package LLVM-declared per-CPU pointer storage; never infer pointee authority."""
import hashlib
import re

ATTRIBUTE = 'ebpfos.percpu.pointer.read'
STORE_ATTRIBUTE = 'ebpfos.percpu.pointer.write'
FIELDS = ('percpu_source_symbol', 'percpu_source_section', 'minimum_bytes',
          'storage_alignment', 'object_lifetime', 'pointer_value_authority')


def annotate_accesses(text, providers):
    if ATTRIBUTE in text or STORE_ATTRIBUTE in text:
        raise ValueError('reserved per-CPU LLVM annotation already exists')
    annotations = {}
    for provider in providers:
        d = provider.get('semantic_descriptor', {})
        template = d.get('template', '')
        args = d.get('arguments', [])
        if (provider.get('provider_kind') != 'verified-koperation-leaf' or
                d.get('abi') != 'direct' or d.get('qualifiers') not in ('', 'sideeffect') or
                d.get('template_sha256') != 'sha256:' + hashlib.sha256(template.encode()).hexdigest() or
                not args or args[0].get('type') != 'ptr' or
                args[0].get('value_kind') != 'dynamic'):
            continue
        key = None
        if (template in ('movq %gs:$1, $0', 'movq %gs:${1:a}, $0') and
                d.get('signature') == 'i64(ptr)' and len(args) == 1 and
                (d.get('constraints') == '=r,i,~{dirflag},~{fpsr},~{flags}' or
                 (d.get('constraints') == '=r,*m,~{dirflag},~{fpsr},~{flags}' and
                  args[0].get('llvm_prefix') == 'ptr elementtype(ptr)'))):
            key = ATTRIBUTE
        elif (template == 'movq $1, %gs:$0' and
                d.get('signature') == 'void(ptr,i64)' and len(args) == 2 and
                args[0].get('llvm_prefix') == 'ptr elementtype(ptr)' and
                args[1].get('type') == 'i64' and args[1].get('value_kind') == 'dynamic' and
                d.get('constraints') == '=*m,re,~{dirflag},~{fpsr},~{flags}'):
            key = STORE_ATTRIBUTE
        if key:
            annotations[provider['symbol']] = (key, 'volatile' if d['qualifiers'] else 'ordinary')
    output = []
    for line in text.splitlines():
        match = re.match(r'^(?:define|declare)\b.*?@([\w.$-]+)\(', line)
        if match and match[1] in annotations:
            key, mode = annotations[match[1]]
            attribute = f' "{key}"="{mode}"'
            if line.rstrip().endswith('{'):
                line = line.rstrip()[:-1] + attribute + ' {'
            else:
                line += attribute
        output.append(line)
    return '\n'.join(output) + '\n'


def validate(records):
    if not isinstance(records, list):
        raise ValueError('LLVM per-CPU storage records are malformed')
    seen = set()
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("LLVM per-CPU storage record is malformed")
        symbol = record.get('arena_root_symbol')
        if (not isinstance(symbol, str) or not symbol or symbol in seen or
                record.get('identity') != 'llvm-percpu-pointer-root:' + symbol or
                not isinstance(record.get('percpu_source_symbol'), str) or
                not record['percpu_source_symbol'] or
                not isinstance(record.get('percpu_source_section'), str) or
                not record['percpu_source_section'].startswith('.data..percpu') or
                type(record.get('minimum_bytes')) is not int or record['minimum_bytes'] != 8 or
                type(record.get('storage_alignment')) is not int or
                record['storage_alignment'] < 8 or record['storage_alignment'] & (record['storage_alignment'] - 1) or
                record.get('mutability') != 'successor-owned-writable-arena' or
                record.get('object_lifetime') != 'percpu-storage-instance' or
                record.get('pointer_value_authority') != 'unproved' or
                record.get('lowering_count_policy') != 'canonical-bpf-relocation-closure'):
            raise ValueError('LLVM per-CPU storage contract is malformed')
        seen.add(symbol)


def storage_offset(record, symbols, offset_of, cpu_delta, arena_bytes):
    validate([record])
    matches = [s for s in symbols if s.get('name') == record['percpu_source_symbol']
               and s.get('symbol_type') == 1]
    if len(matches) != 1:
        raise ValueError('LLVM per-CPU storage source identity is ambiguous')
    source = matches[0]
    if (source.get('section') != record['percpu_source_section'] or
            type(source.get('bytes')) is not int or
            source['bytes'] != record['minimum_bytes'] or
            source.get('donor_resource') is not False or
            type(cpu_delta) is not int or cpu_delta < 0):
        raise ValueError('LLVM per-CPU storage source bounds or authority differ')
    offset = offset_of(source, 0) + cpu_delta
    if not 0 <= offset <= arena_bytes - record['minimum_bytes'] or offset % record['storage_alignment']:
        raise ValueError('LLVM per-CPU storage instance is outside its aligned extent')
    return offset
