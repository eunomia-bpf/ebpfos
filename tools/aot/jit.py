"""Finish objects emitted by the image's x86 BPF JIT with native patch tables.

This edits ELF metadata. Instruction selection remains in bpf_jit_comp.c.
The optional site input uses verifier-rewritten BPF instruction coordinates.
"""
import argparse
import json
from pathlib import Path
import struct
import subprocess

from tools.aot.elf import ELF, RELA
from tools.aot.native_sequence import merge_native


def finish(source, output, sites=(), *, section=None, binding=None):
    image = ELF(source)
    functions = list(image.functions())
    if len(functions) != 1:
        raise ValueError('one JIT function per input object is required')
    symbol, function, text, start, size = functions[0]
    merge_native(image)
    if section is not None:
        # Keep the original lifetime and native section classification.
        image.sections[text].name = section
        for relocation in image.sections:
            if relocation.header[1] in (4, 9) and relocation.header[7] == text:
                relocation.name = ('.rela' if relocation.header[1] == 4 else '.rel')+section
    if binding is not None:
        image.symbols[symbol][1] = (binding << 4) | 2
    offsets_section = next(s for s in image.sections if s.name == '.bpf.aot.offsets')
    offsets = struct.unpack('<' + 'I' * (len(offsets_section.data) // 4), offsets_section.data)

    def point(insn):
        if not isinstance(insn, int) or not 0 <= insn < len(offsets):
            raise ValueError('patch site outside the rewritten program')
        return offsets[insn]

    def undefined(name):
        for index, sym in enumerate(image.symbols):
            if image.symbol_name(sym) == name:
                return index
        image.add_global(name, 0)
        return len(image.symbols) - 1

    # A local text-section symbol keeps private/global function binding separate
    # from references in native PC-relative patch records.
    text_symbol = next((index for index, sym in enumerate(image.symbols)
                       if sym[1] & 15 == 3 and image.symbol_sections[index] == text), symbol)
    tables = {}

    def table(name, flags=2, align=4, entsize=0):
        if name not in tables:
            index = image.add_section(name, b'', flags=flags, align=align, entsize=entsize)
            rela = image.add_section('.rela' + name, b'', kind=4, align=8,
                                     link=image.symtab, info=index, entsize=RELA.size)
            tables[name] = index, rela
        return tables[name]

    def relocate(rela, offset, target, kind, addend=0):
        if target == text_symbol and text_symbol == symbol:
            addend -= start
        image.sections[rela].data += RELA.pack(offset, (target << 32) | kind, addend)

    ranges = []
    for site in sites:
        kind = site['kind']
        address = point(site['insn']) + site.get('byte_offset', 0)
        end = point(site['end_insn']) if 'end_insn' in site else address + 5
        if not start <= address < end <= start + size:
            raise ValueError('patch range outside the emitted function')
        # Alternatives can share an original range (ALTERNATIVE_2). Other
        # overlapping patch sites would let independent kernel patchers collide.
        for lo, hi, oldkind in ranges:
            if address < hi and lo < end and not (kind == oldkind == 'alternative'):
                raise ValueError('overlapping kernel patch sites')
        ranges.append((address, end, kind))
        if kind == 'alternative':
            replacement = bytes.fromhex(site['replacement'])
            length = end - address
            if len(replacement) > length or max(length, len(replacement)) > 255:
                raise ValueError('alternative exceeds the reserved native patch range')
            alt, alt_rela = table('.altinstructions', align=1, entsize=14)
            new, new_rela = table('.altinstr_replacement', flags=6, align=1)
            base = len(image.sections[alt].data)
            new_offset = len(image.sections[new].data)
            image.sections[alt].data += struct.pack('<iiIBB', 0, 0, site['ft_flags'], length, len(replacement))
            image.sections[new].data += replacement
            # A section symbol for replacement bytes. Undefined-name lookups
            # cannot stand in for this section-relative reference.
            image.add_global('.__aot_' + function + '_replacement_' + str(new_offset), new, new_offset)
            replacement_symbol = len(image.symbols) - 1
            image.symbols[replacement_symbol][1] = 0x10  # definition, build-local unique name
            relocate(alt_rela, base, text_symbol, 2, address)
            relocate(alt_rela, base + 4, replacement_symbol, 2)
            for rel in site.get('relocations', []):
                offset, width = rel['offset'], 8 if rel['type'] == 1 else 4
                if not 0 <= offset <= len(replacement) - width:
                    raise ValueError('replacement relocation outside its bytes')
                if any(replacement[offset:offset+width]):
                    raise ValueError('replacement relocation operand must be zero')
                relocate(new_rela, new_offset + offset, undefined(rel['symbol']), rel['type'], rel.get('addend', 0))
        elif kind == 'jump_label':
            # x86 jump labels reserve an unconditional five-byte JMP or NOP.
            code = image.sections[text].data[address:end]
            if len(code) != 5 or not (code[:1] == b'\xe9' or code == b'\x0f\x1f\x44\x00\x00'):
                raise ValueError('jump label requires the kernel five-byte patch slot')
            index, rela = table('__jump_table', flags=3, align=8, entsize=16)
            base = len(image.sections[index].data)
            image.sections[index].data += b'\0' * 16
            relocate(rela, base, text_symbol, 2, address)
            target = point(site['target_insn'])
            if not start <= target < start + size:
                raise ValueError('jump-label target outside the emitted function')
            relocate(rela, base + 4, text_symbol, 2, target)
            flags = site.get('key_flags', 0)
            if flags & ~3:
                raise ValueError('invalid static-key flags')
            relocate(rela, base + 8, undefined(site['key']), 24, flags)  # R_X86_64_PC64
        elif kind == 'static_call':
            if end - address != 5 or image.sections[text].data[address] not in (0xe8, 0xe9):
                raise ValueError('static call requires a five-byte call or tail jump')
            key = site['key']
            if not key.startswith('__SCK__'):
                raise ValueError('static-call key must use the kernel symbol convention')
            undefined(key)
            target = undefined('__SCT__' + key[len('__SCK__'):])
            rela = next(s for s in image.sections if s.header[1] == 4 and s.header[7] == text)
            records = [RELA.unpack_from(rela.data, at) for at in range(0, len(rela.data), RELA.size)]
            records = [r for r in records if r[0] != address + 1]
            records.append((address + 1, (target << 32) | 4, -4))
            rela.data = b''.join(RELA.pack(*r) for r in records)
            # Objtool recognizes the ordinary kernel trampoline relocation and
            # emits .static_call_sites, including INIT/TAIL flags, itself.
        else:
            raise ValueError('unsupported kernel patch site: ' + kind)
    for sym in list(image.symbols):
        name = image.symbol_name(sym)
        if name.startswith('__SCT__'):
            undefined('__SCK__' + name[len('__SCT__'):])
    image.write(output)


def config_values(path):
    return dict(line.split('=', 1) for line in Path(path).read_text().splitlines()
                if line.startswith('CONFIG_') and '=' in line and
                not line.startswith('CONFIG_PAHOLE_VERSION='))


def objtool(path, tool, config, log):
    values = config_values(config)
    command = [str(tool), '--stackval', '--static-call', '--noinstr', '--link', '--werror']
    for option, switch in [('CONFIG_UNWINDER_ORC', '--orc'),
                           ('CONFIG_X86_KERNEL_IBT', '--ibt'),
                           ('CONFIG_MITIGATION_RETPOLINE', '--retpoline'),
                           ('CONFIG_MITIGATION_RETHUNK', '--rethunk'),
                           ('CONFIG_MITIGATION_SLS', '--sls')]:
        if values.get(option) == 'y':
            command.append(switch)
    command.append(str(path))
    result = subprocess.run(command, capture_output=True, text=True)
    Path(log).write_text(json.dumps(dict(argv=command, rc=result.returncode,
                                         stdout=result.stdout, stderr=result.stderr), indent=2) + '\n')
    result.check_returncode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--sites', type=Path)
    parser.add_argument('--section')
    parser.add_argument('--objtool', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--log', type=Path, required=True)
    args = parser.parse_args()
    sites = json.loads(args.sites.read_text()) if args.sites else []
    finish(args.source, args.output, sites, section=args.section)
    objtool(args.output, args.objtool, args.config, args.log)


if __name__ == '__main__':
    main()
