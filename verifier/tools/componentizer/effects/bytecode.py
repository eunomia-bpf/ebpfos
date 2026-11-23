"""Read-only BPF CFG, stack-byte initialization and write observations.

The lattice intersects initialized bytes at joins and preserves only equal
register/stack aliases. Opaque calls with escaped stack pointers remain open.
It is a report abstraction, not a replacement for the kernel verifier.
"""
from collections import deque
from dataclasses import dataclass
import struct

from tools.aot.elf import ELF, btf_extensions, btf_records


@dataclass(frozen=True)
class Instruction:
    pc: int
    code: int
    dst: int
    src: int
    off: int
    imm: int

    @property
    def width(self):
        return {0: 4, 8: 2, 16: 1, 24: 8}[self.code & 0x18]


def decode(data):
    if len(data) % 8:
        raise ValueError('partial BPF instruction')
    rows = {}
    pc = 0
    while pc * 8 < len(data):
        code, regs, off, imm = struct.unpack_from('<BBhi', data, pc * 8)
        rows[pc] = Instruction(pc, code, regs & 15, regs >> 4, off, imm)
        if code == 0x18:
            if (pc + 2) * 8 > len(data):
                raise ValueError('incomplete double-width immediate')
            pc += 2
        else:
            pc += 1
    return rows


def successors(insn):
    cls, op = insn.code & 7, insn.code & 0xf0
    next_ = insn.pc + (2 if insn.code == 0x18 else 1)
    if cls in (5, 6):
        if op == 0x90:
            return []
        if op == 0:
            return [insn.pc + 1 + (insn.imm if cls == 6 else insn.off)]
        if op != 0x80:
            return [next_, insn.pc + 1 + insn.off]
    return [next_]


def join(left, right):
    a, ar, asp, au = left
    b, br, bsp, bu = right
    return (a & b, tuple(x if x == y else None for x, y in zip(ar, br)),
            tuple((key, value) for key, value in asp if dict(bsp).get(key) == value), au | bu)


def analyze(data, *, call_names=None, call_writes=None, call_arity=None, call_origins=None):
    """Must-initialize each byte on every CFG predecessor before its read.

    call_writes is an explicit boundary table: {call_target: [{argument,size}]}.
    A declared output range is initialized only for an unconditional, complete
    write contract. Other escaped stack arguments keep reads open.
    """
    instructions = decode(data)
    if not instructions:
        return dict(reads=[], writes=[], unknown=['empty function'], states={})
    call_names, call_writes, call_arity = call_names or {}, call_writes or {}, call_arity or {}
    call_origins = call_origins or {}
    start = min(instructions)
    # The observed frozen listing also uses native-ABI r11--r15. Keep their
    # entry values unknown while tracking explicit copies/operations on them.
    initial = [None] * 16
    for index in range(1, 6):
        initial[index] = ('arg', index)
    initial[10] = ('stack', 0)
    states = {start: (frozenset(), tuple(initial), (), frozenset())}
    pending = deque([start])
    reads, writes, unknown = {}, {}, set()

    def step(insn, state, record=False):
        initialized, registers, spills, uncertain = state
        initialized, registers, spills, uncertain = set(initialized), list(registers), dict(spills), set(uncertain)
        code, dst, src, off, imm = insn.code, insn.dst, insn.src, insn.off, insn.imm
        cls, op = code & 7, code & 0xf0
        if max(dst, src) > 15:
            unknown.add('invalid register at ' + str(insn.pc))
            return state
        if code == 0x18:
            upper = struct.unpack_from('<i', data, (insn.pc + 1) * 8 + 4)[0]
            registers[dst] = ('constant', (imm & 0xffffffff) | ((upper & 0xffffffff) << 32)) if src == 0 else ('relocated', src, imm, upper)
        elif cls in (1, 2, 3) and code & 0xe0 in (0x60, 0xc0):
            base = registers[src if cls == 1 else dst]
            width = insn.width
            stack = base is not None and base[0] == 'stack'
            if base is None:
                unknown.add('unresolved memory base at ' + str(insn.pc))
            address = base[1] + off if stack else None
            span = set(range(address, address + width)) if stack else set()
            atomic = cls == 3 and code & 0xe0 == 0xc0
            if stack and (cls == 1 or atomic):
                missing = span - initialized
                if record:
                    reads[insn.pc] = dict(instruction=insn.pc, offset=address, width=width,
                        missing_bytes=sorted(missing),
                        status='initialized' if not missing else 'open' if -1 in uncertain else 'uninitialized')
            if cls == 1:
                registers[dst] = (spills.get(address) if stack and width == 8 else
                                  ('load', base, off, width) if not stack and base is not None else None)
            else:
                if not stack and cls == 3 and registers[src] is not None and registers[src][0] == 'stack':
                    uncertain.add(-1)
                    unknown.add('stack pointer stored through non-stack memory at ' + str(insn.pc))
                if record:
                    writes[insn.pc] = dict(instruction=insn.pc, base=base, offset=off, width=width,
                                          stack=stack, atomic=atomic)
                if stack:
                    if not atomic or imm & 0xf0 != 0xf0:  # CMPXCHG may leave the old bytes unchanged.
                        initialized.update(span)
                    for key in list(spills):
                        if span & set(range(key, key + 8)):
                            spills.pop(key)
                    if cls == 3 and not atomic and width == 8 and registers[src] is not None:
                        spills[address] = registers[src]
                if atomic:
                    # CMPXCHG overwrites r0; FETCH/XCHG overwrite the source
                    # register with the old memory value. Preserving either
                    # input here could falsely certify a later branch guard.
                    old = ('load', base, off, width) if base is not None and not stack else None
                    if imm == 0xf1:
                        registers[0] = old
                    elif imm & 1:
                        registers[src] = old
        elif cls in (4, 7):
            right = registers[src] if code & 8 else ('constant', imm)
            if op == 0xb0:
                registers[dst] = (('sxt', off, right) if code & 8 and off in (8,16,32) else
                                  right if cls == 7 else ('u32', right))
            elif op in (0, 0x10) and cls == 7 and right is not None and right[0] == 'constant' and registers[dst] is not None and registers[dst][0] == 'stack':
                registers[dst] = ('stack', registers[dst][1] + (right[1] if op == 0 else -right[1]))
            else:
                left = registers[dst]
                registers[dst] = ('alu', cls, op, left, right) if left is not None and right is not None else None
        elif cls in (5, 6) and op == 0x80:
            name = call_names.get(insn.pc, 'opaque:' + str(imm))
            arguments = registers[1:call_arity.get(name, 5) + 1]
            escaped = [r for r in arguments if r is not None and r[0] == 'stack']
            contracts = call_writes.get(name)
            if escaped and contracts is None:
                uncertain.add(-1)
                unknown.add('stack argument escapes through unmodelled call at ' + str(insn.pc))
            for contract in contracts or []:
                argument = registers[contract['argument']]
                if argument is not None and argument[0] == 'stack':
                    initialized.update(range(argument[1], argument[1] + contract['size']))
            value = ('return', name, tuple(arguments), call_origins.get(insn.pc, insn.pc))
            for index in range(6):
                registers[index] = None
            registers[0] = value
        elif cls in (5, 6):
            pass
        else:
            unknown.add('unmodelled opcode ' + hex(code) + ' at ' + str(insn.pc))
            # Do not preserve a possibly overwritten alias across an unknown op.
            registers[dst] = None
            uncertain.add(-1)
        return frozenset(initialized), tuple(registers), tuple(sorted(spills.items())), frozenset(uncertain)

    while pending:
        pc = pending.popleft()
        after = step(instructions[pc], states[pc])
        for target in successors(instructions[pc]):
            if target not in instructions:
                unknown.add('branch/fallthrough outside function at ' + str(pc))
                continue
            merged = after if target not in states else join(states[target], after)
            if merged != states.get(target):
                states[target] = merged
                pending.append(target)
    for pc, state in sorted(states.items()):
        step(instructions[pc], state, record=True)
    return dict(reads=list(reads.values()), writes=list(writes.values()), unknown=sorted(unknown),
                states=states, instructions=instructions)


def metadata_from_btf(raw):
    strings, records, _ = btf_records(raw)
    metadata = {}
    for ident, (name, info, target, payload) in enumerate(records, 1):
        row = dict(name=ELF.string(strings, name), kind=(info >> 24) & 31,
                   count=info & 0xffff, target=target, payload=payload)
        if row['kind'] in (4, 5):
            row['fields'] = [dict(name=ELF.string(strings, name), type=type_,
                offset_bits=offset & 0xffffff if info & (1 << 31) else offset,
                bitfield_size=offset >> 24 if info & (1 << 31) else 0)
                for name, type_, offset in struct.iter_unpack('<III', payload)]
        metadata[ident] = row
    return metadata, strings


def captured_functions(capture, kernel_types=None):
    """The exact libbpf-submitted stream and BTF, including linked subprograms."""
    raw = bytes.fromhex(capture['insns'])
    metadata, strings = metadata_from_btf(bytes.fromhex(capture['btf']))
    info = bytes.fromhex(capture['func_info'])
    stride = capture['func_info_record_size']
    if stride < 8 or len(info) % stride:
        raise ValueError('invalid captured func_info stride')
    functions = [struct.unpack_from('<II', info, at) for at in range(0, len(info), stride)]
    if (not functions or functions[0][0] != 0 or sorted(functions) != functions
            or len({item[0] for item in functions}) != len(functions)
            or len(raw) % 8 or len(raw) // 8 != capture['insn_count']
            or functions[-1][0] >= len(raw) // 8):
        raise ValueError('captured program function offsets are incomplete/unordered')
    names = {offset: metadata[type_]['name'] for offset, type_ in functions}
    line_info = bytes.fromhex(capture['line_info'])
    line_stride = capture['line_info_record_size']
    if line_info and (line_stride < 16 or len(line_info) % line_stride):
        raise ValueError('invalid captured line_info stride')
    lines = [struct.unpack_from('<IIII', line_info, at) for at in range(0, len(line_info), line_stride)] if line_info else []
    result = []
    for index, (start, _) in enumerate(functions):
        end = functions[index + 1][0] if index + 1 < len(functions) else len(raw) // 8
        code = raw[start * 8:end * 8]
        calls = {}
        for pc, insn in decode(code).items():
            if insn.code & 7 in (5, 6) and insn.code & 0xf0 == 0x80:
                target = names.get(start + pc + 1 + insn.imm) if insn.src == 1 else None
                if insn.src == 2 and insn.off == 0:
                    target = (kernel_types or {}).get(insn.imm, {}).get('name')
                if target:
                    calls[pc] = target
        result.append(dict(function=names[start], index=index, program_start=start, code=code,
            parameter_names=[ELF.string(strings, name) for name, _ in struct.iter_unpack('<II', metadata[metadata[functions[index][1]]['target']]['payload'])],
            calls=calls, types=metadata, lines=[dict(instruction=pc - start,
                file=ELF.string(strings, file), source=ELF.string(strings, source),
                line=coordinate >> 10, column=coordinate & 1023)
                for pc, file, source, coordinate in lines if start <= pc < end]))
    return result


def object_functions(path):
    """Reuse the existing ELF/BTF readers; no object or metadata regeneration."""
    image = ELF(path, machine=247)
    sections = {section.name: section.data for section in image.sections}
    metadata = metadata_from_btf(sections['.BTF'])[0] if '.BTF' in sections else {}
    ext = btf_extensions(sections.get('.BTF.ext'), sections.get('.BTF', b'')) if '.BTF' in sections else []
    names = {index: image.symbol_name(symbol) for index, symbol in enumerate(image.symbols)}
    relocs = {}
    for index, section in enumerate(image.sections):
        if section.header[1] in (4, 9):
            for relocation in image.relocation_entries(index):
                relocs[section.header[7], relocation[0]] = names.get(relocation[1] >> 32)
    result = []
    for _, name, section, offset, size in image.functions():
        calls = {int((position - offset) // 8): target for (owner, position), target in relocs.items()
                 if owner == section and offset <= position < offset + size}
        lines = []
        for kind, label, records in ext or []:
            if kind == 'line' and bytes.fromhex(label).decode() == image.sections[section].name:
                for at, file, source, coordinate in records:
                    if offset <= at < offset + size:
                        lines.append(dict(instruction=(at - offset) // 8, file=bytes.fromhex(file).decode(),
                            source=bytes.fromhex(source).decode(), line=coordinate >> 10, column=coordinate & 1023))
        result.append(dict(function=name, section=image.sections[section].name, offset=offset,
            code=image.sections[section].data[offset:offset + size], calls=calls, lines=lines, types=metadata))
    return result


def unwrap(types, ident):
    seen = set()
    while ident in types and types[ident]['kind'] in (8, 9, 10, 11, 18):
        if ident in seen:
            return None
        seen.add(ident)
        ident = types[ident]['target']
    return ident


def size_of(types, ident):
    ident = unwrap(types, ident)
    row = types.get(ident, {})
    if row.get('kind') == 2:
        return 8
    if row.get('kind') in (1, 4, 5, 6, 16, 19):
        return row['target']
    if row.get('kind') == 3:
        element, _, count = struct.unpack('<III', row['payload'])
        width = size_of(types, element)
        return width * count if width is not None else None
    return None


def member(types, ident, offset, width):
    """An unambiguous BTF field path, preserving type/name/bit offset/width."""
    ident = unwrap(types, ident)
    row = types.get(ident, {})
    if row.get('kind') == 2:
        return member(types, row['target'], offset, width)
    if row.get('kind') in (4, 5):
        # btf_types retains numeric string offsets. The object reader below
        # supplies decoded member names from the same BTF string table.
        matches = []
        for field in row.get('fields', []):
            start, field_type = field['offset_bits'], field['type']
            bits = field.get('bitfield_size') or ((size_of(types, field_type) or 0) * 8)
            if offset * 8 >= start and (offset + width) * 8 <= start + bits:
                child = types.get(unwrap(types, field_type), {})
                aggregate = child.get('kind') in (3, 4, 5)
                suffix = member(types, field_type, offset - start // 8, width) if aggregate else None
                if aggregate and suffix is None:
                    continue  # An unresolved union is not a grant for its whole byte extent.
                matches.append(([(row['name'], field['name'], start, bits)] + suffix[0], suffix[1]) if suffix
                               else ([(row['name'], field['name'], start, bits)], field_type))
        return matches[0] if len(matches) == 1 else None
    if row.get('kind') == 3:
        element, _, count = struct.unpack('<III', row['payload'])
        size = size_of(types, element)
        if size and 0 <= offset // size < count and offset % size + width <= size:
            suffix = member(types, element, offset % size, width)
            return ([('array', offset // size)] + suffix[0], suffix[1]) if suffix else ([('array', offset // size)], element)
    if offset == 0 and size_of(types, ident) == width:
        return [], ident
    return None


def prototype(types, name):
    funcs = [row for row in types.values() if row['kind'] == 12 and row['name'] == name]
    if len(funcs) != 1:
        return None
    proto = types.get(funcs[0]['target'], {})
    if proto.get('kind') != 13:
        return None
    return dict(result=proto['target'], args=[item[1] for item in struct.iter_unpack('<II', proto['payload'])])


def value_path(value, types, function):
    """Resolve symbolic register loads against actual program BTF prototypes."""
    if value is None:
        return None
    if value[0] == 'arg':
        proto = prototype(types, function)
        return ([('argument', value[1])], proto['args'][value[1] - 1]) if proto and value[1] <= len(proto['args']) else None
    if value[0] == 'load':
        parent = value_path(value[1], types, function)
        path = list(parent[0]) if parent else []
        offset = value[2]
        while path and path[-1][0] == 'address_offset':
            offset += path.pop()[1]
        field = member(types, parent[1], offset, value[3]) if parent else None
        return (path + field[0], field[1]) if field else None
    if value[0] == 'return':
        proto = prototype(types, value[1])
        args = tuple(value_term(item, types, function) for item in value[2][:len(proto['args'])]) if proto else ()
        origin = value[3] if len(value) > 3 else None
        return ([('return', value[1], args, origin)], proto['result']) if proto and all(arg is not None for arg in args) else None
    if value[0] == 'alu' and value[1] == 7 and value[2] in (0, 0x10) and value[4][0] == 'constant':
        parent = value_path(value[3], types, function)
        offset = value[4][1] * (1 if value[2] == 0 else -1)
        if parent:
            # Retain an address displacement until the consuming load/store
            # supplies its width; value_term records it explicitly.
            return parent[0] + [('address_offset', offset)], parent[1]
    return None


def value_term(value, types, function):
    if value is None:
        return None
    path = value_path(value, types, function)
    if path:
        return ('typed_path', tuple(tuple(item) for item in path[0]))
    if value[0] == 'constant':
        return value
    if value[0] == 'stack':
        return ('frame_address', value[1])
    if value[0] == 'u32':
        operand = value_term(value[1], types, function)
        return ('u32', operand) if operand is not None else None
    if value[0] == 'sxt':
        operand = value_term(value[2], types, function)
        return ('sxt', value[1], operand) if operand is not None else None
    if value[0] == 'alu':
        a, b = (value_term(item, types, function) for item in value[3:])
        return ('alu', value[1], value[2], a, b) if a is not None and b is not None else None
    if value[0] == 'return':
        args = tuple(value_term(item, types, function) for item in value[2])
        return ('return', value[1], args, value[3] if len(value) > 3 else None) if all(arg is not None for arg in args) else None
    return None


def guards(analysis, pc, types, function):
    """Control dependence from dominators and paths that stop at a retry."""
    insns, states = analysis['instructions'], analysis['states']
    nodes = set(states)
    dom = analysis.get('_dominators')
    if dom is None:
        pred = {node: set() for node in nodes}
        for node in nodes:
            for child in successors(insns[node]):
                if child in nodes:
                    pred[child].add(node)
        entry = min(nodes)
        all_ = sum(1 << node for node in nodes)
        dom = {node: (1 << entry if node == entry else all_) for node in nodes}
        changed = True
        while changed:
            changed = False
            for node in sorted(nodes - {entry}):
                bits = all_
                for parent in pred[node]:
                    bits &= dom[parent]
                bits |= 1 << node
                if bits != dom[node]:
                    dom[node], changed = bits, True
        analysis['_dominators'] = dom

    def reaches(start, cut):
        seen, todo = set(), [start]
        while todo:
            node = todo.pop()
            if node == cut or node in seen or node not in nodes:
                continue
            if node == pc:
                return True
            seen.add(node)
            todo.extend(successors(insns[node]))
        return False

    result, complete = [], True
    for node in sorted(nodes):
        insn = insns[node]
        children = successors(insn)
        if node == pc or len(children) != 2 or not dom[pc] & (1 << node):
            continue
        available = [reaches(child, node) for child in children]
        if available.count(True) != 1:
            continue
        regs = states[node][1]
        left = value_term(regs[insn.dst], types, function)
        right = value_term(regs[insn.src], types, function) if insn.code & 8 else ('constant', insn.imm)
        complete &= left is not None and right is not None
        result.append((insn.code & 7, insn.code & 0xf0, left, right, available[1]))
    return result, complete
