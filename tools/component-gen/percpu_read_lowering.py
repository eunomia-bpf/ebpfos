"""Lower authenticated, directly rooted GS reads to CPU-bound BPF loads."""
import hashlib
import re
import struct


def lower(program, calls, addresses, symbols, semantics, cpu, delta, runtime_bytes):
    address_by_instruction = {a['instruction']: a for a in addresses}
    targets = set()
    for index in range(len(program) // 8):
        op, regs, off, imm = struct.unpack_from('<BBhi', program, index * 8)
        if op == 0x85 and regs >> 4 == 1:
            targets.add(index + 1 + imm)
        elif op & 7 in (5, 6) and op not in (0x85, 0x95):
            targets.add(index + 1 + off)
    lowered = []
    for call in calls:
        descriptor = semantics.get(call.get('provider_id'), {})
        template = descriptor.get('template', '')
        match = re.fullmatch(r'mov([bwlq]) %gs:(?:\$1|\$\{1:a\}), \$0', template)
        if not match or call.get('provider_kind') != 'verified-koperation-leaf':
            continue
        width = {'b': 1, 'w': 2, 'l': 4, 'q': 8}[match[1]]
        args = descriptor.get('arguments', [])
        if (descriptor.get('abi') != 'direct' or
                descriptor.get('signature') != f'i{width * 8}(ptr)' or
                descriptor.get('qualifiers') not in ('', 'sideeffect') or
                descriptor.get('constraints') != '=r,i,~{dirflag},~{fpsr},~{flags}' or
                len(args) != 1 or args[0].get('type') != 'ptr' or
                args[0].get('value_kind') != 'dynamic' or
                call.get('descriptor_identities') != [descriptor.get('descriptor_identity')] or
                descriptor.get('template_sha256') != 'sha256:' + hashlib.sha256(template.encode()).hexdigest()):
            continue
        place = call['instruction']
        address = address_by_instruction.get(place - 2, {})
        symbol = symbols.get(address.get('provider_id'), {})
        offset = address.get('arena_offset')
        addend = address.get('provider_addend')
        if (place in targets or place - 1 in targets or place < 2 or
                address.get('binding_kind') != 'upstream-map-value-relocation' or
                address.get('arena_slot') != 1 or
                not symbol.get('section', '').startswith('.data..percpu') or
                symbol.get('donor_resource') is not False or
                type(addend) is not int or type(offset) is not int or
                type(symbol.get('bytes')) is not int or
                not 0 <= addend <= symbol['bytes'] - width or
                type(delta) is not int or delta < 0 or
                not 0 <= offset + delta <= runtime_bytes - width):
            continue
        original = bytes(program[(place - 2) * 8:(place + 1) * 8])
        if (struct.unpack_from('<BBhi', original) != (0x18, 0x21, 0, 1) or
                struct.unpack_from('<BBhi', original, 8) != (0, 0, 0, offset) or
                original[16] != 0x85):
            continue
        # The input is a source-declared per-CPU object. Specialize its storage
        # address, never the loaded value: pointer-valued data remains a scalar
        # until a separate lifetime/identity proof supports dereferencing it.
        struct.pack_into('<i', program, (place - 1) * 8 + 4, offset + delta)
        opcode = {1: 0x71, 2: 0x69, 4: 0x61, 8: 0x79}[width]
        struct.pack_into('<BBhi', program, place * 8, opcode, 0x10, 0, 0)
        record = dict(instruction=place, cpu=cpu, percpu_delta=delta,
                      descriptor_identity=descriptor['descriptor_identity'],
                      input_symbol_identity=symbol['id'], bytes=width,
                      source_arena_offset=offset, cpu_arena_offset=offset + delta,
                      original_bpf_sha256='sha256:' + hashlib.sha256(original).hexdigest(),
                      emitted_bpf_hex=bytes(program[(place - 2) * 8:(place + 1) * 8]).hex(),
                      loaded_value_substituted=False, native_fallback=0)
        address.update(arena_offset=offset + delta, cpu=cpu, percpu_delta=delta)
        for key in ('verifier_placeholder_identity', 'publication_requires_hash_bound_native_emit',
                    'verifier_placeholder', 'verifier_result_classification'):
            call.pop(key, None)
        call.update(binding_kind='canonical-percpu-memory-read',
                    publication_retains_canonical_bpf=True,
                    loaded_value_classification='scalar', cpu=cpu)
        lowered.append(record)
    return lowered
