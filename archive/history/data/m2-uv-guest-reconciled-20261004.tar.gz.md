# m2-uv-guest-reconciled-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-uv-guest-reconciled-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `9e3eed14da86` (per-function cut, pass `b691a79765ff`, driver `unrecorded`, sections on, guest features `b10f15f42304`): compiled **857/1031**, stock verified **140/1031** (ordinary 857/140; dead-entry retry +0/+0); vs prior +2 compiled / +0 verified (both new objects lack the cleaned stack pair, so 0 gains attributable to this pass); first failures: verifier_pointer_type=412, unmapped_x86_operation=94, verifier_invalid_access=72, libbpf_open_failed=68, verifier_unknown_opcode=65, verifier_reject=44, unresolved_external_btf=37, llvm_error=19, libbpf_load_failed=19, unmapped_inline_asm=18, codegen_failed=11, bpf_return_abi=10, bpf_call_abi=8, builtin_memcpy=6, backend_select=6, entry_failed=2; x86 opcode/section split: opcode:pushf=33, section:.altinstructions=21, opcode:cli=9, section:__ex_table=7, opcode:sti=5 (all); hub table, denied native imports: 360 load cases; static native sites: 3441 in compiled objects, 266 in admitted objects; 9 four-vCPU KVM batches; raw `results/p-asm-lifter-20261004/dead-stackframes/canonical-cut`. Arena compat isolates; it does not verify.
> - `4cc2a32269a2` (per-function cut, pass `4cc2a32269a2`, driver `4cc2a322`, sections on, guest features `b10f15f42304`): compiled **853/1031**, stock verified **137/1031** (ordinary 853/135; dead-entry retry +0/+2); vs prior +0 compiled / +0 verified; first failures: verifier_pointer_type=390, unmapped_x86_operation=90, verifier_invalid_access=72, libbpf_open_failed=70, verifier_unknown_opcode=64, verifier_reject=62, unresolved_external_btf=38, llvm_err [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-uv-guest-reconciled-20261004/coverage.tsv`: counts.first_failure.unresolved_external_btf=114
- `m2-uv-guest-reconciled-20261004/coverage.tsv`: counts.first_failure.unmapped_x86_operation=94
- `m2-uv-guest-reconciled-20261004/coverage.tsv`: rows=1031
- `m2-uv-guest-reconciled-20261004/bindings.tsv`: rows=1031
- `m2-uv-guest-reconciled-20261004.tar.gz:artifact-counts`: regular_files=2
- `m2-uv-guest-reconciled-20261004.tar.gz:artifact-counts`: member_bytes=402920

The extract contains 3,173 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-uv-guest-reconciled-20261004.tar.gz.001.csv](m2-uv-guest-reconciled-20261004.tar.gz.001.csv).
