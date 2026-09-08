"""Lower authenticated, directly rooted GS memory effects to CPU-bound BPF."""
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


def lower_stores(program, calls, addresses, symbols, semantics, cpu, delta, runtime_bytes):
    """Retain direct GS write effects; never infer the stored value's type."""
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
        match = re.fullmatch(r'mov([bwlq]) \$1, %gs:\$0', template)
        if not match or call.get('provider_kind') != 'verified-koperation-leaf':
            continue
        width = {'b': 1, 'w': 2, 'l': 4, 'q': 8}[match[1]]
        args = descriptor.get('arguments', [])
        constraint = {1: 'qi', 2: 'ri', 4: 'ri', 8: 're'}[width]
        if (descriptor.get('abi') != 'direct' or
                descriptor.get('signature') != f'void(ptr,i{width * 8})' or
                descriptor.get('qualifiers') not in ('', 'sideeffect') or
                descriptor.get('constraints') != f'=*m,{constraint},~{{dirflag}},~{{fpsr}},~{{flags}}' or
                len(args) != 2 or args[0].get('type') != 'ptr' or
                args[0].get('value_kind') != 'dynamic' or
                args[1].get('type') != f'i{width * 8}' or
                args[1].get('value_kind') not in ('dynamic', 'constant') or
                call.get('descriptor_identities') != [descriptor.get('descriptor_identity')] or
                descriptor.get('template_sha256') != 'sha256:' + hashlib.sha256(template.encode()).hexdigest()):
            continue
        place = call['instruction']
        cursor, displacement = place - 1, 0
        # Recognize only straight-line argument setup: r2 value moves and r1
        # constant GEPs. No other instruction may observe a rebased r1.
        while cursor >= 0 and cursor + 1 not in targets:
            op, regs, off, imm = struct.unpack_from('<BBhi', program, cursor * 8)
            if (op == 0xb7 and regs == 2 and off == 0) or (
                    op == 0xbf and regs & 15 == 2 and regs >> 4 != 1 and off == 0 and imm == 0):
                cursor -= 1
            elif (op, regs, off) == (0x07, 1, 0):
                displacement += imm
                cursor -= 1
            else:
                break
        root = cursor - 1
        address = address_by_instruction.get(root, {})
        symbol = symbols.get(address.get('provider_id'), {})
        offset, addend = address.get('arena_offset'), address.get('provider_addend')
        if (root < 0 or any(i in targets for i in range(root + 1, place + 1)) or
                address.get('binding_kind') != 'upstream-map-value-relocation' or
                address.get('arena_slot') != 1 or
                not symbol.get('section', '').startswith('.data..percpu') or
                symbol.get('donor_resource') is not False or
                type(offset) is not int or type(addend) is not int or
                type(symbol.get('bytes')) is not int or
                not 0 <= addend + displacement <= symbol['bytes'] - width or
                type(delta) is not int or delta < 0 or
                not 0 <= offset + delta < runtime_bytes or
                not 0 <= offset + delta + displacement <= runtime_bytes - width or
                struct.unpack_from('<BBhi', program, root * 8) != (0x18, 0x21, 0, 1) or
                struct.unpack_from('<BBhi', program, (root + 1) * 8) != (0, 0, 0, offset) or
                program[place * 8] != 0x85):
            continue
        original = bytes(program[root * 8:(place + 1) * 8])
        struct.pack_into('<i', program, (root + 1) * 8 + 4, offset + delta)
        opcode = {1: 0x73, 2: 0x6b, 4: 0x63, 8: 0x7b}[width]
        struct.pack_into('<BBhi', program, place * 8, opcode, 0x21, 0, 0)
        address.update(arena_offset=offset + delta, cpu=cpu, percpu_delta=delta)
        for key in ('verifier_placeholder_identity', 'publication_requires_hash_bound_native_emit',
                    'verifier_placeholder', 'verifier_result_classification'):
            call.pop(key, None)
        call.update(binding_kind='canonical-percpu-memory-write',
                    publication_retains_canonical_bpf=True, cpu=cpu)
        lowered.append(dict(instruction=place, cpu=cpu, percpu_delta=delta,
            descriptor_identity=descriptor['descriptor_identity'],
            input_symbol_identity=symbol['id'], bytes=width,
            source_arena_offset=offset + displacement,
            cpu_arena_offset=offset + delta + displacement,
            original_bpf_sha256='sha256:' + hashlib.sha256(original).hexdigest(),
            emitted_bpf_hex=bytes(program[root * 8:(place + 1) * 8]).hex(),
            stored_value_substituted=False, native_fallback=0))
    return lowered


def lower_increments(program, calls, addresses, symbols, semantics, cpu, delta, runtime_bytes):
    """Lower rooted, void per-CPU inc/dec effects to upstream BPF atomic add."""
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
        match = re.fullmatch(r'(inc|dec)(l|q) %gs:\$0', template)
        if not match or call.get('provider_kind') != 'verified-koperation-leaf':
            continue
        width, amount = (4 if match[2] == 'l' else 8), (1 if match[1] == 'inc' else -1)
        arguments = descriptor.get('arguments', [])
        if (descriptor.get('abi') != 'direct' or descriptor.get('signature') != 'void(ptr,ptr)' or
                descriptor.get('qualifiers') not in ('', 'sideeffect') or
                descriptor.get('constraints') != '=*m,*m,~{dirflag},~{fpsr},~{flags}' or
                len(arguments) != 2 or any(a.get('type') != 'ptr' or
                    a.get('value_kind') != 'dynamic' for a in arguments) or
                call.get('descriptor_identities') != [descriptor.get('descriptor_identity')] or
                descriptor.get('template_sha256') != 'sha256:' + hashlib.sha256(template.encode()).hexdigest()):
            continue
        place = call['instruction']
        root, duplicate = place - 4, place - 2
        first, second = address_by_instruction.get(root, {}), address_by_instruction.get(duplicate, {})
        symbol = symbols.get(first.get('provider_id'), {})
        offset, addend = first.get('arena_offset'), first.get('provider_addend')
        if (root < 0 or any(i in targets for i in range(root + 1, place + 1)) or
                any(a.get('binding_kind') != 'upstream-map-value-relocation' or
                    a.get('arena_slot') != 1 for a in (first, second)) or
                any(first.get(k) != second.get(k) for k in ('provider_id','arena_offset','provider_addend')) or
                not symbol.get('section', '').startswith('.data..percpu') or
                symbol.get('donor_resource') is not False or type(offset) is not int or
                type(addend) is not int or type(symbol.get('bytes')) is not int or
                not 0 <= addend <= symbol['bytes'] - width or type(delta) is not int or delta < 0 or
                not 0 <= offset + delta <= runtime_bytes - width or (offset + delta) % width or
                struct.unpack_from('<BBhi',program,root*8) != (0x18,0x21,0,1) or
                struct.unpack_from('<BBhi',program,(root+1)*8) != (0,0,0,offset) or
                struct.unpack_from('<BBhi',program,duplicate*8) != (0x18,0x22,0,1) or
                struct.unpack_from('<BBhi',program,(duplicate+1)*8) != (0,0,0,offset) or
                program[place*8] != 0x85):
            continue
        original = bytes(program[root*8:(place+1)*8])
        struct.pack_into('<i',program,(root+1)*8+4,offset+delta)
        struct.pack_into('<BBhi',program,duplicate*8,0x18,2,0,amount)
        struct.pack_into('<BBhi',program,(duplicate+1)*8,0,0,0,0 if amount > 0 else -1)
        struct.pack_into('<BBhi',program,place*8,0xc3 if width == 4 else 0xdb,0x21,0,0)
        first.update(arena_offset=offset+delta,cpu=cpu,percpu_delta=delta)
        addresses.remove(second)
        for key in ('verifier_placeholder_identity', 'publication_requires_hash_bound_native_emit',
                    'verifier_placeholder', 'verifier_result_classification'):
            call.pop(key, None)
        call.update(binding_kind='canonical-percpu-atomic-update',
                    publication_retains_canonical_bpf=True,cpu=cpu)
        lowered.append(dict(instruction=place,cpu=cpu,percpu_delta=delta,bytes=width,
            delta=amount,descriptor_identity=descriptor['descriptor_identity'],
            input_symbol_identity=symbol['id'],source_arena_offset=offset,
            cpu_arena_offset=offset+delta,removed_duplicate_address=dict(second),
            original_bpf_sha256='sha256:'+hashlib.sha256(original).hexdigest(),
            emitted_bpf_hex=bytes(program[root*8:(place+1)*8]).hex(),native_fallback=0))
    return lowered
