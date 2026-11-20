"""Retire orphan native side code after its original body is replaced."""
from bisect import bisect_right
import struct

from tools.aot.elf import RELA
from tools.aot.x86 import instruction_biases, instruction_edges


def contains(ranges, section, offset):
    intervals = ranges.get(section, ())
    index = bisect_right(intervals, (offset, float('inf')))-1
    return index >= 0 and offset < intervals[index][1]


def retired_replacements(image, replaced, width, patch_tables, decoder=None):
    """Return orphan side-code ranges; preserve all externally reached code.

    x86 alt_instr ends with instrlen/replacementlen. Its two PC-relative
    fields name the original site and the replacement bytes. A replacement
    may be shared by several records, so retiring one record alone does not
    make its bytes dead. Native code can reference them directly as well.
    """
    candidates, live = {}, {}
    for rel in image.sections:
        if rel.header[1] != 4 or image.sections[rel.header[7]].name != '.altinstructions':
            continue
        table = image.sections[rel.header[7]].data
        entries = {RELA.unpack_from(rel.data, at)[0]: RELA.unpack_from(rel.data, at)
                   for at in range(0, len(rel.data), RELA.size)}
        for at in range(0, len(table), width):
            original, replacement = entries.get(at), entries.get(at+4)
            if original is None or replacement is None:
                continue
            _, original_info, _ = original
            _, info, addend = replacement
            section = image.symbol_sections[info >> 32]
            if image.sections[section].name != '.altinstr_replacement':
                continue
            start = image.symbols[info >> 32][4]+addend
            end = start+table[at+width-1]
            if start == end:
                continue
            target = candidates if image.symbol_sections[original_info >> 32] in replaced else live
            target.setdefault(section, set()).add((start, end))
    # Exception entries identify in-place fixup entry points. Adjacent entries
    # bound candidates; decoded local edges below retain shared tails and
    # fallthrough from any live entry.
    fixups = {}
    for rel in image.sections:
        if rel.header[1] != 4 or image.sections[rel.header[7]].name != '__ex_table':
            continue
        entries = {RELA.unpack_from(rel.data, at)[0]: RELA.unpack_from(rel.data, at)
                   for at in range(0, len(rel.data), RELA.size)}
        for at in range(0, len(image.sections[rel.header[7]].data), patch_tables['__ex_table']):
            original, fixup = entries.get(at), entries.get(at+4)
            if original is None or fixup is None:
                continue
            _, info, addend = fixup
            section = image.symbol_sections[info >> 32]
            if image.sections[section].name != '.fixup':
                continue
            start = image.symbols[info >> 32][4]+addend
            fixups.setdefault(section, {}).setdefault(start, []).append(
                image.symbol_sections[original[1] >> 32] in replaced)
    for section, entries in fixups.items():
        starts = sorted(entries)
        for start, end in zip(starts, starts[1:]+[len(image.sections[section].data)]):
            target = candidates if all(entries[start]) else live
            target.setdefault(section, set()).add((start, end))

    # Linux also annotates independently extractable special-section entries.
    # Use the same boundaries as objtool's create_fake_symbols(), rather than
    # guessing auxiliary instruction sequences or assigning whole sections.
    annotated = {}
    for rel in image.sections:
        if rel.header[1] != 4 or image.sections[rel.header[7]].name != '.discard.annotate_data':
            continue
        table = image.sections[rel.header[7]].data
        for at in range(0, len(rel.data), RELA.size):
            offset, info, addend = RELA.unpack_from(rel.data, at)
            section = image.symbol_sections[info >> 32]
            if (image.sections[section].name == '.altinstr_aux' and
                    struct.unpack_from('<I', table, offset+4)[0] == 1):  # ANNOTYPE_DATA_SPECIAL
                annotated.setdefault(section, set()).add(image.symbols[info >> 32][4]+addend)
    for section, starts in annotated.items():
        starts = sorted(starts)
        candidates.setdefault(section, set()).update(zip(starts, starts[1:]+[len(image.sections[section].data)]))
    # Inline asm can branch into an anonymous side section without a patch
    # table. Only consider sections actually reached by displaced code, with
    # no independently visible entry or function. Any retained code/data edge
    # below keeps the section. Never infer ownership from a section spelling.
    functions = {section for _, _, section, _, _ in image.functions()}
    visible = {section for symbol, section in zip(image.symbols, image.symbol_sections)
               if symbol[1] >> 4 and 0 < section < len(image.sections)}
    protected = replaced | functions | visible | set(live)
    anonymous = set()
    changed = True
    while changed:
        changed = False
        for rel in image.sections:
            if (rel.header[1] != 4 or
                    rel.header[7] not in replaced and rel.header[7] not in candidates):
                continue
            for at in range(0, len(rel.data), RELA.size):
                _, info, _ = RELA.unpack_from(rel.data, at)
                section = image.symbol_sections[info >> 32]
                if (0 < section < len(image.sections) and image.sections[section].header[2] & 4
                        and section not in protected and section not in candidates):
                    anonymous.add(section)
                    candidates[section] = {(0, len(image.sections[section].data))}
                    changed = True
    for symbol, section in zip(image.symbols, image.symbol_sections):
        if symbol[1] >> 4:
            live.setdefault(section, set()).update((start, end)
                for start, end in candidates.get(section, ()) if start <= symbol[4] < end)
    ranges = {}
    for section, intervals in candidates.items():
        kept = sorted((start, end) for start, end in intervals
                      if not any(start < b and a < end for a, b in live.get(section, ())))
        merged = []
        for start, end in kept:
            if merged and start < merged[-1][1]:
                merged[-1] = merged[-1][0], max(end, merged[-1][1])
            else:
                merged.append((start, end))
        ranges[section] = merged
    queries = {}
    if decoder:
        for rel in image.sections:
            if rel.header[1] != 4 or rel.header[7] in replaced:
                continue
            source = image.sections[rel.header[7]]
            if not source.header[2] & 4:
                continue
            for at in range(0, len(rel.data), RELA.size):
                offset, info, _ = RELA.unpack_from(rel.data, at)
                if image.symbol_sections[info >> 32] in ranges and info & 0xffffffff in (2, 4):
                    queries.setdefault(rel.header[7], set()).add(offset)
    biases = {section: instruction_biases(decoder, image.sections[section].data, places)
              for section, places in queries.items()}
    edges = {}
    if decoder:
        for section in ranges:
            places = {RELA.unpack_from(rel.data, at)[0]
                      for rel in image.sections if rel.header[1] == 4 and rel.header[7] == section
                      for at in range(0, len(rel.data), RELA.size)}
            edges[section] = instruction_edges(decoder, image.sections[section].data, places,
                fallthrough=image.sections[section].name != '.altinstr_replacement')
    else:
        # Auxiliary entries execute in place. Without decoded fallthrough and
        # local branch edges their independent retirement is not established.
        for section in set(annotated) | set(fixups) | anonymous:
            ranges[section] = []
    # Keep a range if live allocated code/data reaches it outside the patch
    # tables being retired. Repeat because retaining one range can make its
    # outgoing edge to a second range live. The conservative 15-byte margin
    # covers x86 PC-relative instruction bias without decoding dead code.
    changed = True
    while changed:
        changed = False
        for section, references in edges.items():
            for source, destination in references:
                if contains(ranges, section, source):
                    continue
                old = ranges[section]
                remaining = [(a, b) for a, b in old if not a <= destination < b]
                if remaining != old:
                    ranges[section] = remaining
                    changed = True
        for rel in image.sections:
            source_section = rel.header[7]
            if rel.header[1] != 4 or source_section in replaced:
                continue
            source = image.sections[source_section]
            if not source.header[2] & 2 or source.name in patch_tables:
                continue
            for at in range(0, len(rel.data), RELA.size):
                offset, info, addend = RELA.unpack_from(rel.data, at)
                if contains(ranges, source_section, offset):
                    continue
                section = image.symbol_sections[info >> 32]
                address = image.symbols[info >> 32][4]+addend
                bias = 0
                if source.header[2] & 4 and info & 0xffffffff in (2, 4):
                    actual = biases.get(source_section, {}).get(offset)
                    if actual is None:
                        bias = 15
                    else:
                        address += actual
                old = ranges.get(section, [])
                remaining = [(a, b) for a, b in old if not a-bias <= address < b]
                if remaining != old:
                    ranges[section] = remaining
                    changed = True
    return ranges


def erase_replacements(image, ranges):
    # Preserve offsets of all retained code. These bytes have no live caller
    # or alternative entry; NOPs also let final objtool decode the section.
    ranges={section:[slice(a,z).indices(len(image.sections[section].data))[:2] for a,z in intervals]
            for section,intervals in ranges.items()}
    for section, intervals in ranges.items():
        data = bytearray(image.sections[section].data)
        for start, end in intervals:
            data[start:end] = b'\x90'*len(data[start:end])
        image.sections[section].data = bytes(data)
    for rel in image.sections:
        if rel.header[1] != 4 or rel.header[7] not in ranges:
            continue
        rel.data = b''.join(rel.data[at:at+RELA.size] for at in range(0, len(rel.data), RELA.size)
                            if not contains(ranges, rel.header[7], RELA.unpack_from(rel.data, at)[0]))
