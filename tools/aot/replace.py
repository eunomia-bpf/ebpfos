"""Combine a relocatable JIT function with its native link context.

The normal kernel linker resolves the result. Original boot patch records
belong to the removed instructions; JIT objects supply their own records.
"""
from bisect import bisect_left, bisect_right
import struct
from tools.aot.elf import ELF, RELA
from tools.aot.x86 import instruction_biases, relative_branches, relax_branches
from tools.aot.alternatives import contains, erase_replacements, retired_replacements


# x86-64 kernel table record sizes (the layouts used by native assembly).
SITE_RECORDS = {
    '.altinstructions': 14, '__jump_table': 16, '__ex_table': 12,
    '.static_call_sites': 8, '__bug_table': None, '__mcount_loc': 8,
    '.smp_locks': 4, '.retpoline_sites': 4, '.return_sites': 4,
    '.call_sites': 4, '.ibt_endbr_seal': 4, '.cfi_sites': 4,
    '.discard.reachable': 4, '.discard.unreachable': 4,
    '.discard.intra_function_calls': 4, '.discard.retpoline_safe': 4,
    '.discard.annotate_insn': 8, '.discard.annotate_data': 8,
}

# A1 runs objtool on each emitted object. Its complete-image conclusions must
# be recomputed after native callers and address-taken entries are joined.
REGENERATED = {'.static_call_sites', '.return_sites', '.retpoline_sites',
               '.call_sites', '.ibt_endbr_seal', '.cfi_sites'}


def relocations(section):
    if len(section.data) % RELA.size:
        raise ValueError('Malformed ELF RELA section: '+section.name)
    return [list(RELA.unpack_from(section.data, n))
            for n in range(0, len(section.data), RELA.size)]


def remap_addrsig(data, symbols):
    output = bytearray()
    value = shift = 0
    for byte in data:
        value |= (byte & 127) << shift
        if byte & 128:
            shift += 7
            continue
        value = symbols[value]
        while value >= 128:
            output.append((value & 127) | 128)
            value >>= 7
        output.append(value)
        value = shift = 0
    if shift:
        raise ValueError('Truncated LLVM address-significance symbol index')
    return bytes(output)


def runtime_group(name):
    return name.startswith(('runtime_ptr_', 'runtime_shift_'))


def runtime_sites(image):
    """Attribute original or JIT runtime patch operands to their functions."""
    bodies = {}
    for _, name, section, offset, size in image.functions():
        bodies.setdefault(section, []).append((offset, offset+size, name))
    groups = {}
    for rel in image.sections:
        if rel.header[1] != 4:
            continue
        group = image.sections[rel.header[7]].name
        if not runtime_group(group):
            continue
        for _, info, addend in relocations(rel):
            symbol = info >> 32
            address = image.symbols[symbol][4]+addend
            for start, end, name in bodies.get(image.symbol_sections[symbol], ()):
                if start <= address < end:
                    groups.setdefault(name, set()).add(group)
    return groups


def remove_native_sites(image, replaced, record_sizes, decoder, consumed_sites=None):
    original = list(zip(image.symbol_sections, (s[4] for s in image.symbols)))
    alternatives = retired_replacements(image, replaced,
        record_sizes.get('.altinstructions', SITE_RECORDS['.altinstructions']), SITE_RECORDS, decoder)
    erase_replacements(image, alternatives)
    removed = {}
    for rel in image.sections:
        if rel.header[1] != 4:
            continue
        target_index = rel.header[7]
        target = image.sections[target_index]
        runtime_capture = runtime_group(target.name)
        if target.name not in SITE_RECORDS and not runtime_capture:
            continue
        width = record_sizes.get(target.name, SITE_RECORDS.get(target.name, 4))
        records = relocations(rel)
        sites = [offset for offset, info, _ in records
                 if image.symbol_sections[info >> 32] in replaced]
        sites += [offset for offset, info, addend in records
                  if contains(alternatives, image.symbol_sections[info >> 32],
                              image.symbols[info >> 32][4]+addend)]
        if not sites:
            continue
        if runtime_capture:
            for _, info, _ in records:
                section = image.symbol_sections[info >> 32]
                if section in replaced and target.name not in (consumed_sites or {}).get(section, ()):
                    raise ValueError('Replaced runtime patch lacks a bound compiler capture: '+target.name)
        if not width:
            raise ValueError('Native patch table needs its image BTF layout: '+target.name)
        dead = {offset//width for offset in sites}
        if len(target.data) % width:
            raise ValueError('Incomplete native patch table: '+target.name)
        kept = [n for n in range(len(target.data)//width) if n not in dead]
        offsets = {old: new for new, old in enumerate(kept)}
        target.data = b''.join(target.data[n*width:(n+1)*width] for n in kept)
        rel.data = b''.join(RELA.pack(offsets[offset//width]*width+offset%width, info, addend)
                            for offset, info, addend in records if offset//width not in dead)
        removed[target_index] = (width, offsets, sorted(dead))

    def position(section, value):
        width, offsets, dead = removed[section]
        record, within = divmod(value, width)
        if record in dead:
            raise ValueError('Reference to removed native patch record: '+image.sections[section].name)
        return (record-bisect_left(dead, record))*width+within

    # Table symbols may name boundaries or entries, rather than section bases.
    for index, symbol in enumerate(image.symbols):
        section = image.symbol_sections[index]
        if section not in removed or symbol[1] & 15 == 3:
            continue
        width, offsets, dead = removed[section]
        record, within = divmod(symbol[4], width)
        if record in dead:
            symbol[3] = 0xfff1  # SHN_ABS; no live site names the removed entry
            image.symbol_sections[index] = 0xfff1
            symbol[4] = symbol[5] = 0
        else:
            symbol[4] = position(section, symbol[4])
    queries = {}
    for rel in image.sections:
        if rel.header[1] != 4 or rel.header[7] in replaced:
            continue
        source = image.sections[rel.header[7]]
        if not source.header[2] & 4:
            continue
        for offset, info, _ in relocations(rel):
            if original[info >> 32][0] in removed and info & 0xffffffff in (2, 4):
                queries.setdefault(rel.header[7], set()).add(offset)
    if queries and not decoder:
        raise ValueError('Native PC-relative patch-table references need the kernel x86 decoder')
    biases = {section: instruction_biases(decoder, image.sections[section].data, places)
              for section, places in queries.items()}
    for rel in image.sections:
        if rel.header[1] != 4 or rel.header[7] in replaced:
            continue
        source = image.sections[rel.header[7]]
        records = relocations(rel)
        for record in records:
            offset, info, addend = record
            index = info >> 32
            section, value = original[index]
            if section not in removed:
                continue
            bias = biases.get(rel.header[7], {}).get(offset, 0)
            try:
                translated = position(section, value+addend+bias)
            except ValueError:
                if source.header[2] & 2:
                    raise
                continue  # Discarded local debug locations are not live references.
            record[2] = translated-image.symbols[index][4]-bias
        rel.data = b''.join(RELA.pack(*r) for r in records)


def separate_function_sections(image, selected, decoder=None):
    """Give selected bodies in shared native text independent link sections.

    Retained neighbours keep their bytes. Resolved assembler branches become
    ordinary relocations when their target moves; short branches are relaxed
    before symbol values, patch records and other relocations are translated.
    """
    selected = set(selected)
    functions, by_name, by_section = list(image.functions()), {}, {}
    for index, name, section, offset, size in functions:
        by_name.setdefault(name, []).append((index, section, offset, size))
        by_section.setdefault(section, []).append((index, name, offset, size))
    groups = {}
    for name in selected:
        choices = by_name.get(name, ())
        if len(choices) != 1:
            continue  # The replacement's ordinary symbol resolution reports it.
        index, section, offset, size = choices[0]
        if any(start != offset for _, _, start, _ in by_section[section]):
            groups.setdefault(section, {})[offset] = (name, size)
    if not groups:
        return
    original = list(zip(image.symbol_sections, (s[4] for s in image.symbols)))
    original_sections = list(image.sections)
    original_data = [section.data for section in original_sections]
    records = [(rel, relocations(rel)) for rel in original_sections if rel.header[1] == 4]
    ranges, translations, branches, fields = {}, {}, {}, {}
    for section, bodies in groups.items():
        code = image.sections[section]
        ranges[section] = []
        for start, (name, size) in sorted(bodies.items()):
            destination = image.add_section(code.name+'.'+name, code.data[start:start+size],
                flags=code.header[2], align=min(code.header[8], start & -start) if start else code.header[8])
            ranges[section].append((start, start+size, destination))
        places = {at for rel, rows in records if rel.header[7] == section for at, _, _ in rows}
        retained = [(start, start+size) for _, _, start, size in by_section[section] if start not in bodies]
        if retained and not decoder:
            raise ValueError('Native branch relocation needs the kernel x86 decoder')
        decoded = relative_branches(decoder, code.data, retained, places) if retained else []
        external = {b['start'] for b in decoded if any(a <= b['target'] < z for a, z, _ in ranges[section])}
        data, translations[section], fields[section] = relax_branches(code.data, decoded, external)
        branches[section] = [b for b in decoded if b['start'] in external]
        code.data = data
        # Keep the old section's geometry for every retained neighbour. No
        # native entry adapter or displaced function body remains here.
        erase_replacements(image, {section: [(translations[section](a), translations[section](z))
                                             for a, z, _ in ranges[section]]})

    def destination(section, offset):
        intervals = ranges.get(section, ())
        index = bisect_right(intervals, (offset, float('inf'), float('inf')))-1
        if index >= 0 and offset < intervals[index][1]:
            start, _, target = intervals[index]
            return target, offset-start
        return section, translations[section](offset) if section in translations else offset

    # Determine PC-relative instruction bias before editing symbol values or
    # relocation coordinates. Data table PC-relative fields have no such bias.
    queries = {}
    for rel, rows in records:
        source = rel.header[7]
        if not original_sections[source].header[2] & 4:
            continue
        for at, info, _ in rows:
            if (original[info >> 32][0] in groups and info & 0xffffffff in (2, 4)
                    and destination(source, at)[0] == source):
                queries.setdefault(source, set()).add(at)
    biases = {section: instruction_biases(decoder, original_data[section], places)
              for section, places in queries.items()}
    for index, (section, value) in enumerate(original):
        if section not in groups or image.symbols[index][1] & 15 == 3:
            continue
        mapped, value = destination(section, value)
        old_size = image.symbols[index][5]
        if mapped == section and old_size:
            image.symbols[index][5] = translations[section](original[index][1]+old_size)-value
        image.symbol_sections[index] = mapped
        image.symbols[index][4] = value

    section_symbols = {image.symbol_sections[i]: i for i, symbol in enumerate(image.symbols)
                       if symbol[1] & 15 == 3}
    def section_symbol(section):
        if section not in section_symbols:
            image.add_global('', section)
            image.symbols[-1][1] = 3  # local STT_SECTION; ordered before write
            image.symbols[-1][0] = 0
            section_symbols[section] = len(image.symbols)-1
        return section_symbols[section]

    by_destination, pending = {}, {}
    for rel, _ in records:
        by_destination.setdefault(rel.header[7], rel)
        rel.data = b''
    def append(source, at, symbol, kind, addend):
        if source not in by_destination:
            number = image.add_section('.rela'+image.sections[source].name, b'', kind=4,
                flags=0x40 | (image.sections[source].header[2] & 0x200), link=image.symtab,
                info=source, align=8, entsize=RELA.size)
            by_destination[source] = image.sections[number]
        pending.setdefault(source, []).append(RELA.pack(at, (symbol << 32) | kind, addend))
    for rel, rows in records:
        source = rel.header[7]
        for at, info, addend in rows:
            mapped_source, mapped_at = destination(source, at)
            if mapped_source != source:
                continue  # Displaced instructions supply no native relocations.
            symbol, kind = info >> 32, info & 0xffffffff
            section, value = original[symbol]
            if section in groups:
                bias = biases.get(source, {}).get(at, 0)
                target, offset = destination(section, value+addend+bias)
                if target != image.symbol_sections[symbol]:
                    symbol = section_symbol(target)
                addend = offset-image.symbols[symbol][4]-bias
            append(mapped_source, mapped_at, symbol, kind, addend)
    for section, rows in branches.items():
        for branch in rows:
            field, width, end = fields[section][branch['start']]
            target, offset = destination(section, branch['target'])
            append(section, field, section_symbol(target), {1: 15, 2: 13, 4: 2}[width], offset-(end-field))
    for section, rows in pending.items():
        by_destination[section].data = b''.join(rows)
    # A split COMDAT member remains in its original group, including its new
    # relocation section. Its signature is the same native symbol as before.
    for group in original_sections:
        if group.header[1] != 17:
            continue
        words = list(struct.unpack('<'+'I'*(len(group.data)//4), group.data))
        members = set(words[1:])
        for section in groups:
            if section in members:
                for _, _, target in ranges[section]:
                    words.append(target)
                    if target in by_destination:
                        words.append(image.sections.index(by_destination[target]))
        group.data = struct.pack('<'+'I'*len(words), *words)


def remove_native_jump_tables(image, replaced):
    """Retire anonymous code-address tables read only by displaced code.

    LLVM's machine jump tables have only section symbols, unlike source
    objects. Every byte is a code-address relocation. Keep named storage and
    any table referenced by surviving allocated code or data; those references
    still need the ordinary interior-instruction check below.
    """
    defined = {section for symbol, section in zip(image.symbols, image.symbol_sections)
               if symbol[1] & 15 != 3}
    tables, readers = {}, {}
    for rel in image.sections:
        if rel.header[1] != 4:
            continue
        source = rel.header[7]
        records = relocations(rel)
        tables.setdefault(source, []).extend(records)
        if image.sections[source].header[2] & 2:
            for _, info, _ in records:
                readers.setdefault(image.symbol_sections[info >> 32], set()).add(source)
    retired = set()
    for index, records in tables.items():
        section = image.sections[index]
        if (index in defined or section.header[1] != 1 or
                section.header[2] & 7 != 2 or not section.data or
                section.header[2] & (0x400 | 0x200000) or  # TLS or GNU_RETAIN
                not readers.get(index) or not readers[index] <= replaced):
            continue
        end = 0
        for offset, info, _ in sorted(records):
            width = {1: 8, 2: 4, 10: 4, 11: 4, 24: 8}.get(info & 0xffffffff)
            if offset != end or width is None or image.symbol_sections[info >> 32] not in replaced:
                break
            end += width
        else:
            if end == len(section.data):
                section.data = b''
                retired.add(index)
    for rel in image.sections:
        if rel.header[1] == 4 and rel.header[7] in retired:
            rel.data = b''


def replace_entry_table(image, entry_sites, replaced):
    """Keep native reservations and retained JIT NOPs in the same table."""
    fields = ('ebpfos_native_entry_functions', 'ebpfos_native_entry_offsets',
              'ebpfos_native_entry_function_count')
    definitions = {}
    indices = {name: [] for name in fields}
    for index, symbol in enumerate(image.symbols):
        name = image.symbol_name(symbol)
        if name not in indices:
            continue
        indices[name].append(index)
        if image.symbol_sections[index]:
            if name in definitions:
                raise ValueError('Ambiguous native entry table: '+name)
            definitions[name] = index
    records = {}

    def data(position, size):
        section, offset = position
        if not 0 < section < len(image.sections) or offset < 0:
            raise ValueError('Invalid native entry table position')
        payload = image.sections[section].data
        if offset + size > len(payload):
            raise ValueError('Truncated native entry table')
        return payload[offset:offset+size]

    def position(index, addend=0):
        return image.symbol_sections[index], image.symbols[index][4]+addend

    def pointer(at):
        data(at, 8)
        if at[0] not in records:
            rows = records[at[0]] = {}
            for section in image.sections:
                if (section.header[1] == 4 and section.header[6] == image.symtab
                        and section.header[7] == at[0]):
                    for offset, info, addend in relocations(section):
                        rows.setdefault(offset, []).append((info, addend))
        rows = records[at[0]].get(at[1], [])
        if len(rows) != 1 or rows[0][0] & 0xffffffff != 1:
            raise ValueError('Native entry pointer needs one absolute relocation')
        info, addend = rows[0]
        return info >> 32, addend

    sites = []
    count = definitions.get(fields[2])
    if count is not None:
        number, = struct.unpack('<I', data(position(count), 4))
        if number:
            if fields[0] not in definitions:
                raise ValueError('Native entry table has no functions pointer')
            table = position(*pointer(position(definitions[fields[0]])))
            data(table, number*8)
            offsets = bytes([4])*number
            if fields[1] in definitions:
                offsets = data(position(*pointer(position(definitions[fields[1]]))), number)
            for index, offset in enumerate(offsets):
                symbol, addend = pointer((table[0], table[1]+index*8))
                if position(symbol, addend) not in replaced:
                    sites.append((symbol, addend, offset))
    elif definitions:
        raise ValueError('Native entry table has no count')
    sites.extend((symbol, 0, offset | 0x80) for symbol, offset, _ in entry_sites)
    if not sites and not definitions and not entry_sites:
        return
    # Pointer globals retain their identity so existing weak references and
    # both kernel/compiler readers see the same immutable combined arrays.
    slots = len(sites)*8
    globals_at = (slots+len(sites)+7) & ~7
    payload = b'\0'*slots + bytes(offset for _, _, offset in sites)
    payload += b'\0'*(globals_at-len(payload)+16)+struct.pack('<I', len(sites))
    section = image.add_section('.rodata.ebpfos.native.entries', payload, flags=2, align=8)
    base = len(image.symbols)
    image.symbols.append([0, 3, 0, section if section < 0xff00 else 0xffff, 0, 0])
    image.symbol_sections.append(section)
    relocations_out = [RELA.pack(index*8, (symbol << 32)|1, addend)
                       for index, (symbol, addend, _) in enumerate(sites)]
    relocations_out.extend((RELA.pack(globals_at, (base << 32)|1, 0),
                            RELA.pack(globals_at+8, (base << 32)|1, slots)))
    image.add_section('.rela.rodata.ebpfos.native.entries', b''.join(relocations_out),
                      kind=4, link=image.symtab, info=section, align=8, entsize=RELA.size)
    for name, at, size in zip(fields, (globals_at, globals_at+8, globals_at+16), (8, 8, 4)):
        if not indices[name]:
            image.add_global(name, section, at, size)
            indices[name].append(len(image.symbols)-1)
        for index in indices[name]:
            symbol = image.symbols[index]
            symbol[1] = 0x11  # STB_GLOBAL, STT_OBJECT
            symbol[3] = section if section < 0xff00 else 0xffff
            symbol[4:6] = [at, size]
            image.symbol_sections[index] = section


def replace_functions(image, entries, *, record_sizes=None, decoder=None, runtime_captures=None):
    """entries: native symbol name -> JIT object path; returns replaced names.

    Aliases share the same new body. Native entry padding stays before its
    original symbol; no native body or executable adapter remains at the entry.
    """
    separate_function_sections(image, entries, decoder)
    native, by_section, names = {}, {}, {}
    for index, name, section, offset, size in image.functions():
        native.setdefault(name, []).append((index, section, offset, size))
        by_section.setdefault(section, []).append((index, name, offset, size))
    for number, symbol in enumerate(image.symbols):
        names.setdefault(image.symbol_name(symbol), []).append(number)
    plan, planned = [], set()
    for name, path in entries.items():
        choices = native.get(name, [])
        if len(choices) != 1:
            raise ValueError('Native function is absent or ambiguous: '+name)
        index, section, prefix, _ = choices[0]
        aliases = [body for body in by_section[section] if body[2] == prefix]
        if (section, prefix) in planned:
            raise ValueError('Multiple replacements select one aliased native body: '+name)
        jit = ELF(path)
        roots = [(i, s, o, size) for i, n, s, o, size in jit.functions() if n == name]
        if len(roots) != 1 or roots[0][2] != 0:
            raise ValueError('JIT object must define its original function at offset zero: '+name)
        plan.append((name, index, section, prefix, aliases, jit, roots[0]))
        planned.add((section, prefix))
    replaced = {p[2] for p in plan}
    consumed_sites = {section: set((runtime_captures or {}).get(name, ())) |
                      runtime_sites(jit).get(name, set())
                      for name, _, section, _, _, jit, _ in plan}
    remove_native_sites(image, replaced, record_sizes or {}, decoder, consumed_sites)
    remove_native_jump_tables(image, replaced)
    # Native metadata which names an interior instruction must be regenerated.
    allowed = {'__patchable_function_entries', '.discard.addressable'}
    starts = {p[2]: p[3] for p in plan}
    for rel in image.sections:
        if rel.header[1] != 4 or rel.header[7] in replaced:
            continue
        source = image.sections[rel.header[7]]
        if not source.header[2] & 2 or source.name in allowed or source.name in SITE_RECORDS:
            continue
        for _, info, addend in relocations(rel):
            sym_index = info >> 32
            sec = image.symbol_sections[sym_index]
            if sec in replaced:
                offset = image.symbols[sym_index][4]+addend
                bias = -4 if info & 0xffffffff in (2, 4) else 0
                if not bias <= offset <= starts[sec]:
                    raise ValueError('Live native reference to a replaced instruction: '+source.name)
    for rel in image.sections:
        if rel.header[1] == 4 and rel.header[7] in replaced:
            rel.data = b''

    by_destination = {}
    for section in image.sections:
        if section.header[1] == 4 and section.header[6] == image.symtab:
            by_destination.setdefault(section.header[7], section)
    strings = image.sections[image.sections[image.symtab].header[6]]
    strings.data = bytearray(strings.data)
    entry_sites = []
    for name, native_index, target, prefix, aliases, jit, root in plan:
        root_index, root_section, _, size = root
        old = image.sections[target]
        old.data = old.data[:prefix]+jit.sections[root_section].data
        # The upstream JIT already emits its trampoline patch instruction.
        # Retain that site's identity for L1; never insert entry space here.
        if any(s.name == '.bpf.aot.offsets' for s in jit.sections):
            code = jit.sections[root_section].data
            offset = 4 if code.startswith(b'\xf3\x0f\x1e\xfa') else 0
            if size >= offset+5 and code[offset:offset+5] == b'\x0f\x1f\x44\x00\x00':
                entry_sites.append((native_index, offset, size))
        old.header[8] = max(old.header[8], jit.sections[root_section].header[8])
        for index, _, _, _ in aliases:
            image.symbols[index][5] = size
        section_map = {0: 0, root_section: target}
        skipped = {jit.symtab, jit.shstr, jit.sections[jit.symtab].header[6]}
        # Final vmlinux objtool regenerates ORC over the complete linked image.
        for number, section in enumerate(jit.sections):
            if (number in section_map or number in skipped or section.header[1] in (0, 2, 3, 4, 18)
                    or section.name.startswith('.orc_') or section.name in REGENERATED
                    or section.name in ('.bpf.aot.offsets', '.bpf.aot.native')):
                continue
            section_map[number] = image.add_section(section.name, section.data,
                flags=section.header[2], align=section.header[8], kind=section.header[1],
                entsize=section.header[9])
            # NOBITS has memory size without file bytes. Preserve the ELF
            # extent for every imported section before the writer lays it out.
            image.sections[section_map[number]].header[5] = section.header[5]
        for number, destination in section_map.items():
            header = jit.sections[number].header
            if header[2] & 0x80:  # SHF_LINK_ORDER
                image.sections[destination].header[6] = section_map[header[6]]
            if header[2] & 0x40:  # SHF_INFO_LINK
                image.sections[destination].header[7] = section_map[header[7]]
        referenced = {info >> 32 for section in jit.sections
                      if section.header[1] == 4 and section.header[7] in section_map
                      for _, info, _ in relocations(section)}
        symbol_map = {0: 0, root_index: native_index}
        for number, symbol in enumerate(jit.symbols):
            if number in symbol_map:
                continue
            spelling = jit.symbol_name(symbol)
            section = jit.symbol_sections[number]
            if section == 0 and spelling:
                candidates = names.get(spelling, [])
                global_candidates = [i for i in candidates if image.symbols[i][1] >> 4 != 0]
                if global_candidates:
                    candidates = global_candidates
                if len(candidates) == 1:
                    symbol_map[number] = candidates[0]
                    continue
                # A relocatable input need not contain the final definition.
                # Preserve the original undefined binding and relocation;
                # Kbuild's linker resolves it or reports the real failure.
            if section not in section_map:
                if symbol[3] in (0xfff1, 0xfff2):
                    mapped = section
                elif number not in referenced:
                    continue
                else:
                    raise ValueError('Unsupported JIT symbol section: '+spelling)
            else:
                mapped = section_map[section]
            copied = symbol.copy()
            copied[0] = len(strings.data)
            strings.data += spelling.encode()+b'\0'
            if section == root_section:
                copied[4] += prefix
            copied[3] = mapped if mapped < 0xff00 else 0xffff
            symbol_map[number] = len(image.symbols)
            names.setdefault(spelling, []).append(len(image.symbols))
            image.symbols.append(copied)
            image.symbol_sections.append(mapped)
        for section in jit.sections:
            if section.header[1] != 4 or section.header[7] not in section_map:
                continue
            destination = section_map[section.header[7]]
            bias = prefix if destination == target else 0
            data = b''.join(RELA.pack(offset+bias, (symbol_map[info >> 32] << 32)|(info & 0xffffffff), addend)
                            for offset, info, addend in relocations(section))
            existing = by_destination.get(destination)
            if existing is not None:
                existing.data += data
            else:
                number = image.add_section('.rela'+image.sections[destination].name, data,
                                          kind=4, flags=0x40, link=image.symtab, info=destination,
                                          align=8, entsize=RELA.size)
                by_destination[destination] = image.sections[number]
        for number, mapped in section_map.items():
            if number and jit.sections[number].name == '.llvm_addrsig':
                image.sections[mapped].data = remap_addrsig(jit.sections[number].data, symbol_map)
                image.sections[mapped].header[6] = image.symtab
    strings.data = bytes(strings.data)
    replace_entry_table(image, entry_sites, planned)
    if entry_sites:
        # The same exclusion used by native reservations prevents another
        # patch owner from placing a breakpoint inside the JIT's instruction.
        blacklist = image.add_section('_kprobe_blacklist', b'\0'*(8*len(entry_sites)), flags=2, align=8)
        image.add_section('.rela_kprobe_blacklist',
                          b''.join(RELA.pack(i*8, (symbol << 32)|1, 0)
                                   for i, (symbol, _, _) in enumerate(entry_sites)),
                          kind=4, link=image.symtab, info=blacklist, align=8, entsize=RELA.size)
    # ELF requires local symbols before global symbols. Update their consumers.
    local = [i for i, s in enumerate(image.symbols) if s[1] >> 4 == 0]
    order = local+[i for i, s in enumerate(image.symbols) if s[1] >> 4 != 0]
    remap = {old: new for new, old in enumerate(order)}
    image.symbols = [image.symbols[i] for i in order]
    image.symbol_sections = [image.symbol_sections[i] for i in order]
    image.sections[image.symtab].header[7] = len(local)
    for section in image.sections:
        if section.header[1] == 4 and section.header[6] == image.symtab:
            section.data = b''.join(RELA.pack(offset, (remap[info >> 32] << 32)|(info & 0xffffffff), addend)
                                    for offset, info, addend in relocations(section))
        if section.header[1] == 17 and section.header[6] == image.symtab:
            section.header[7] = remap[section.header[7]]
        if section.name == '.llvm_addrsig':
            section.data = remap_addrsig(section.data, remap)
    return {name for _, _, _, _, aliases, _, _ in plan for _, name, _, _ in aliases}
