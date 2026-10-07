#!/usr/bin/env python3
"""Render the read-only C++ assembly census; never generates product code."""
import argparse
import json
from pathlib import Path


def render(data):
    rows = data['functions']
    matched = sum(any(c['nonrelocated_bytes_match'] for c in r['source_candidates']) for r in rows)
    lines = [
        '# Configured-image functions without IR bodies', '',
        'Canonical BusyBox image: `20261006-2d3e88d9f`, Linux `2d3e88d9f`, LLVM 18.1.3.', '',
        f"The read-only C++ census covers all {data['missing_ir_bodies']} missing bodies in the original {data['image_functions']:,}-function M2 denominator. {matched} have matching assembled-object source candidates. The table ranks each body by the number of original-IR image closures that reach it; counts overlap. Inline-assembly callers are reported separately because M2's headline graph does not include those edges. Intrinsic memory operations also do not add ordinary C call edges.", '',
        '374 names are Linux static-call module-assembly entries emitted by `kernel/arch/x86/include/asm/static_call.h` (`STATIC_CALL_TRAMP_PREFIX` in `kernel/include/linux/static_call_types.h`). They dominate the ranking. The missing-body set therefore is not a set of 497 `.S` implementations. Their runtime-selected targets remain obligations; decoding the boot-time jump does not resolve a mutable static call.', '',
        'The persistent canonical `vmlinux` has changed. Code and special sections below come from the ELF extracted from the original pinned `image.bzImage`, with addresses and exact extents from its saved LLD map. The stripped ELF has no symbol table. Ordinary object input uses ELF symbols and relocations. Source attribution compares every non-relocation byte and exact symbol size with the image; a candidate that differs is retained as unconfirmed. It is never used as an image replacement.', '',
        'Rows without an object or IR-alias source remain explicitly unresolved. `module asm` in the source column identifies the static-call macro family, not its originating translation unit. An IR alias is reported separately from an assembly body. No source filename or ABI is inferred from an entry name.', '',
        'Section records use the x86 Linux layouts: 14-byte `alt_instr`, 12-byte `exception_table_entry`, and 16-byte `jump_entry`, with each signed relative address based on its own field. The configured jump table is empty. The opcode histogram describes the original pre-boot bytes, including unreachable instructions and padding inside symbol extents; it does not claim that alternatives have been applied. Full records, caller constraints and blocked root names are in raw JSON.', '',
        f"Decode results: {len(rows)-data['missing_map_extents']-data['decode_failures']} complete symbol extents, {data['decode_failures']} decoding failures, {data['missing_map_extents']} missing sized extents (`ftrace_ops_list_func`, zero-size in the saved map).", '',
        'Raw: `results/p-asm-files-20261007/` (`census.json`, `objects.tsv`, extracted `image.elf`, build/census/extraction logs). Tool: `tools/componentizer/plan/asm_file_census.cpp`; shared decoder: `asm_object.h`.', '',
        'No KVM execution or stock admission is established by this read-only measurement. The closure-complete headline remains **70/21,462 (0.3262%)**; no unavailable-body barrier is removed.', '',
        '| Function | Original closures blocked | Inline callers | Source / attribution | Bytes | Caller ABI | Sections | MC opcodes (count) |',
        '| --- | ---: | ---: | --- | ---: | --- | --- | --- |',
    ]
    for row in rows:
        candidates = row['source_candidates']
        sources = sorted({c['source'].removeprefix('kernel/') for c in candidates if c['nonrelocated_bytes_match']})
        if not sources:
            sources = sorted({c['source'].removeprefix('kernel/') + ' (unconfirmed)' for c in candidates})
        if not sources and row.get('ir_alias_source'):
            sources = [row['ir_alias_source'].removeprefix('kernel-src/') + ' (IR alias)']
        if not sources and row['function'].startswith('__SCT__'):
            sources = ['arch/x86/include/asm/static_call.h (module asm; unit unresolved)']
        if not sources:
            sources = ['unresolved']
        abi = row.get('ir_signature', '')
        constraints = sorted({b['constraints'] for b in row['caller_constraints']})
        if constraints:
            abi += ('; ' if abi else '') + '; '.join(constraints)
        if not abi:
            abi = row['calling_convention']
        sections = ', '.join(sorted({s['section'] for s in row.get('special_sections', [])})) or 'none observed'
        opcodes = ', '.join(f'{k}:{v}' for k, v in sorted(row.get('opcodes', {}).items())) or row.get('decode_error', 'unknown')
        values = [f"`{row['function']}`", str(row['closures_blocked']), str(len(row['inline_callers'])), '<br>'.join(sources),
                  str(row.get('size', '?')), abi, sections, opcodes]
        lines.append('| ' + ' | '.join(v.replace('|', '&#124;') for v in values) + ' |')
    lines += ['', 'Entry/context-switch obligations remain P7/P8 work: saved architectural state and stack types, IRQ/NMI/task/boot context, exception delivery, return-to-user state and one-opcode KOperations for privileged instructions. An unsupported instruction or context remains a compile error/open problem; this census supplies no native fallback.', '']
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('census', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(render(json.loads(args.census.read_text())))
