"""Bind address-insignificant source constants to final-image ELF data pools.

This copies data and translates data relocations. Machine instructions continue
through the upstream verifier and JIT. Section layout is retained, including
one-past pointers and offsets between adjacent constants.
"""
import argparse
import json
from pathlib import Path
import struct

from tools.aot.elf import ELF, RELA
from tools.aot.outputs import point


def emit_pools(source, output, *, codegen=None, ir=None, pool_namespace=None,
               source_invariants=False, codegen_options=()):
    """Re-emit the retained LLVM input with this object's pool namespace."""
    source, output = Path(source), Path(output)
    if pool_namespace is None:
        point(output, source.resolve())
        return
    from runtime.link.pipeline import emit, codegen_flags
    emit(output.parent, Path(ir) if ir else source.parent/'load.bc', output,
         codegen=codegen or 'bpf-codegen', name=output.stem+'-codegen',
         flags=[*codegen_flags(), '-stack-size-section',
                '--aot-pool-namespace='+pool_namespace, *codegen_options],
         strip_debug=True, source_invariants=source_invariants)


def pool(source, output, sidecar, names=None, namespace=None):
    """Link native data using allocation bindings emitted by LLVM.

    Legacy selectors remain accepted; compiler records own copy permissions
    and binding identities. They cannot be synthesized from those selectors.
    """
    from tools.aot.sections import read_sections
    image = ELF(source, machine=247)
    bindings = read_sections(source, record_section='.BPF.aot.pools')
    sections = {i: bindings[section.name] for i, section in enumerate(image.sections)
                if section.name in bindings}
    if not sections:
        point(output, Path(source).resolve())
        return False
    data = ELF.empty()
    targets, signatures, members = {}, {}, {}
    for index, symbol in sections.items():
        original = image.sections[index]
        targets[index] = data.add_section('.rodata.aot.'+symbol, original.data,
                                          flags=0x202, align=original.header[8])
        data.add_global(symbol, targets[index], size=len(original.data))
        signatures[index] = len(data.symbols)-1
        members[index] = [targets[index]]
    for rel in image.sections:
        index = rel.header[7]
        if index not in sections or rel.header[1] not in (4, 9):
            continue
        records = []
        width = 24 if rel.header[1] == 4 else 16
        for at in range(0, len(rel.data), width):
            offset, info = struct.unpack_from('<QQ', rel.data, at)
            native_kind, pointer_bytes = {2: (1, 8), 3: (10, 4)}[info & 0xffffffff]
            sym_index = info >> 32
            sym = image.symbols[sym_index]
            target = image.symbol_sections[sym_index]
            addend = struct.unpack_from('<q', rel.data, at+16)[0] if width == 24 else \
                struct.unpack_from('<q' if pointer_bytes == 8 else '<i', image.sections[index].data, offset)[0]
            if target in sections:
                binding = sections[target]
                addend += sym[4]
                if pointer_bytes == 4:
                    # A 4-byte pool-target word is an index the consumer
                    # adds to the target pool's base; no 32-bit relocation
                    # can hold a kernel VA, and no consumer treats the
                    # word as a pointer. Resolve S to 0 and keep the
                    # addend, which the final link writes as the offset.
                    data.add_absolute(binding + '_offset_base', 0)
                    number = len(data.symbols)-1
                else:
                    # An 8-byte pool-target word is a pointer the consumer
                    # dereferences: bind to the target pool's own global so
                    # the final link resolves the absolute image address.
                    data.add_global(binding, 0)
                    number = len(data.symbols)-1
            else:
                data.add_global(image.symbol_name(sym), 0)
                number = len(data.symbols)-1
            records.append(RELA.pack(offset, (number << 32) | native_kind, addend))
        members[index].append(data.add_section('.rela'+data.sections[targets[index]].name, b''.join(records),
                         kind=4, flags=0x200, link=data.symtab, info=targets[index], align=8, entsize=24))
    for index, group in members.items():
        data.add_section('.group.'+sections[index], struct.pack('<'+'I'*(1+len(group)), 1, *group),
                         kind=17, link=data.symtab, info=signatures[index], align=4, entsize=4)
    data.add_section('.note.GNU-stack', b'')
    data.write(sidecar)
    point(output, Path(source).resolve())
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--object', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--names-tool', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--namespace', required=True)
    parser.add_argument('--codegen', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    emitted = args.output/'compiled.o'
    emit_pools(args.object, emitted, ir=args.source,
             codegen=args.codegen or args.names_tool.resolve().parent/'bpf-codegen',
             pool_namespace=args.namespace)
    present = pool(emitted, args.output/'program.o', args.output/'constants.o')
    print(json.dumps(dict(constants=present)))


if __name__ == '__main__':
    main()
