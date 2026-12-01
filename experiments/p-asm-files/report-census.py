#!/usr/bin/env python3
"""Render the read-only C++ assembly census; never generates product code."""
import argparse
import json
from pathlib import Path


def render(data):
    rows = data['functions']
    matched = sum(any(c['nonrelocated_bytes_match'] for c in r['source_candidates']) for r in rows)
    module_aliases=[r for r in rows if r.get('module_asm_alias_matches_image_extent') and r.get('module_asm_alias_target_has_body')]
    module_bodies=[r for r in rows if r.get('module_asm_label') and not r['function'].startswith('__SCT__')]
    task_rows=[r for r in rows if r.get('size') and not r['function'].startswith('__SCT__') and not r.get('ir_alias_source')]
    lines = [
        '# Configured-image functions without IR bodies', '',
        'Canonical BusyBox image: `20261006-2d3e88d9f`, Linux `2d3e88d9f`, LLVM 18.1.3.', '',
        f"The read-only C++ census covers all {data['missing_ir_bodies']} missing bodies in the original {data['image_functions']:,}-function M2 denominator. {matched} have matching assembled-object source candidates. The task started with 66 assembled-source matches and 54 decoded but unattributed extents; their 120 rows remain ranked below by the number of original-IR image closures that reach each body. Counts overlap. Inline-assembly callers are reported separately because M2's headline graph does not include those edges. Intrinsic memory operations also do not add ordinary C call edges.", '',
        'The 374 `__SCT__*` entries belong to task SC. Under `docs/design.md` (commit `3ccb12e3`) they compile to typed runtime bindings; their trampoline bytes are not assembly bodies to lift. They remain in the raw 497-row census for denominator accounting and are excluded from the task ranking below. Two explicit IR aliases (`cpu_show_ghostwrite`, `sched_clock_noinstr`) and the one zero-size extent are also accounted separately.', '',
        f"LLVM MC identifies {len(module_aliases)} of the originally unattributed extents as weak module-assembly aliases of an existing C IR definition. Each alias and its target have exactly the same address and size in the saved image. These are additional names for existing code, not {len(module_aliases)} distinct assembly implementations. They remain explicit rows and are not inferred admitted. LLVM MC also identifies {len(module_bodies)} non-trampoline module-assembly labels; three in `arch/x86/kernel/alternative.c` have reconstructed object bytes matching the saved image. `int3_selftest_asm` needs its exception context; `int3_selftest_callee` and `nop_func` are plain computation. Neither a label nor an assignment supplies a calling convention.", '',
        'The persistent canonical `vmlinux` has changed. Code and special sections below come from the ELF extracted from the original pinned `image.bzImage`, with addresses and exact extents from its saved LLD map. The stripped ELF has no symbol table. Ordinary object input uses ELF symbols and relocations. Source attribution compares every non-relocation byte and exact symbol size with the image; a candidate that differs is retained as unconfirmed. It is never used as an image replacement.', '',
        'Rows without a matching object remain explicitly unresolved. No source filename or ABI is inferred from an entry name. An unattributed extent is not asserted to originate in a `.S` file: boot-time C code outside the linked IR and compiler-generated code also need source attribution.', '',
        'Section records use the x86 Linux layouts: 14-byte `alt_instr`, 12-byte `exception_table_entry`, and 16-byte `jump_entry`, with each signed relative address based on its own field. The configured jump table is empty. The opcode histogram describes the original pre-boot bytes, including unreachable instructions and padding inside symbol extents; it does not claim that alternatives have been applied. Full records, caller constraints and blocked root names are in raw JSON.', '',
        f"Decode results: {len(rows)-data['missing_map_extents']-data['decode_failures']} complete symbol extents, {data['decode_failures']} decoding failures, {data['missing_map_extents']} missing sized extents (`ftrace_ops_list_func`, zero-size in the saved map).", '',
        'Raw: `results/p-asm-files-20261007/` (`census.json`, `objects.tsv`, extracted `image.elf`, build/census/extraction logs). Tool: `tools/componentizer/plan/asm_file_census.cpp`; shared decoder: `asm_object.h`.', '',
        'The module-assembly attribution update is in `results/p-asm-attribution-20261007/census-with-module.json`. `asm_module_symbols.h` records MC labels, weak attributes and single-symbol assignments; expressions with offsets are not alias definitions. `asm_module_object.cpp` assembles unchanged original module assembly through MC, including its symbols, code sections and relocations. The `alternative.c` compilation unit supplies its own source filename. The module parser completes with zero diagnostics; an incomplete parse remains reported explicitly.', '',
        'This read-only census establishes no KVM execution or stock admission and removes no unavailable-body barrier. Compilation batches and their measured headlines are in [STATUS.md](STATUS.md); the shared headline belongs to M2.', '',
        '| Function | Original closures blocked | Inline callers | Source / attribution | Bytes | Caller ABI | Sections | MC opcodes (count) |',
        '| --- | ---: | ---: | --- | ---: | --- | --- | --- |',
    ]
    for row in task_rows:
        candidates = row['source_candidates']
        sources = sorted({c['source'].removeprefix('kernel/') for c in candidates if c['nonrelocated_bytes_match']})
        if not sources:
            sources = sorted({c['source'].removeprefix('kernel/') + ' (unconfirmed)' for c in candidates})
        if not sources and row.get('ir_alias_source'):
            sources = [row['ir_alias_source'].removeprefix('kernel-src/') + ' (IR alias)']
        if not sources and row.get('module_asm_alias_matches_image_extent') and row.get('module_asm_alias_target_source'):
            sources = [row['module_asm_alias_target_source'].removeprefix('kernel-src/') + ' (MC weak alias to `' + row['module_asm_alias_target'] + '`, same image extent)']
        if not sources and row.get('module_asm_label'):
            sources = ['original module assembly (compilation unit unresolved)']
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
