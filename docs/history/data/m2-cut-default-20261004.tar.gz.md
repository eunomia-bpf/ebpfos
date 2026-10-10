# m2-cut-default-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-cut-default-20261004.tar.gz`. Run date 2026-10-04 (name); lane M2; stored allocation 658,710,528 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `0679b7746aae` (pass `b691a79765ff`, driver `0679b7746aae`, sections on, guest features `b10f15f42304`): compiled **855/1031**, stock verified **140/1031** (ordinary 855/140; dead-entry retry +0/+0); vs prior +590 compiled / +39 verified; first failures: verifier_pointer_type=369, libbpf_open_failed=178, unmapped_x86_operation=94, verifier_invalid_access=63, verifier_reject=46, unresolved_external_btf=33, llvm_error=21, unmapped_inline_asm=19, libbpf_load_failed=14, verifier_unknown_opcode=12, codegen_failed=11, bpf_return_abi=10, bpf_call_abi=8, builtin_memcpy=6, backend_select=6, entry_failed=1; x86 opcode/section split: opcode:pushf=33, section:.altinstructions=21, opcode:cli=9, section:__ex_table=7, opcode:sti=5 (all); 9 four-vCPU KVM batches; raw `results/u-closure-20261004/canonical-cut`. Denied native imports: 324 load cases. Arena compat isolates; it does not verify.
> - `7650a00e406d` (pass `b691a79765ff`, driver `unrecorded`, sections on, guest features `b10f15f42304`): compiled **265/1031**, stock verified **95/1031** (ordinary 265/95; dead-entry retry +0/+0); first failures: unmapped_x86_operation=737, unresolved_external_btf=84, verifier_pointer_type=34, verifier_invalid_access=33, unmapped_inline_asm=22, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, llvm_error=2, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: opcode:pushf=303, opcode:sti=279, section:.altinstructions=46, opcode:cli=29, opcode:shrl=26 (all); 3 four-vCPU KVM batches; raw `results/p-asm-l [context excerpt ends]

Recorded command/input/tool observations:

- `m2-cut-default-20261004/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-cut-default-20261004/guests/4/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-cut-default-20261004/guests/5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-cut-default-20261004/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-cut-default-20261004/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-cut-default-20261004/ready-koperations/classes.tsv`: counts.status.ready=44
- `m2-cut-default-20261004/ready-koperations/classes.tsv`: counts.status.descriptor_needed=11
- `m2-cut-default-20261004/ready-koperations/classes.tsv`: counts.status.callsite_flags_needed=2
- `m2-cut-default-20261004/source-p-table.tsv`: counts.call_kind.call=571
- `m2-cut-default-20261004/source-p-table.tsv`: counts.call_kind.callbr=11
- `m2-cut-default-20261004/source-p-table.tsv`: counts.call_kind.module=384

The extract contains 85,786 observation/field/table rows from 129 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19,024 regular files and read 16,187 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-cut-default-20261004/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-cut-default-20261004/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-cut-default-20261004/section-features.tsv: 768 rows disagree with the table header
- m2-cut-default-20261004/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m2-cut-default-20261004.tar.gz.001.csv](m2-cut-default-20261004.tar.gz.001.csv), [m2-cut-default-20261004.tar.gz.002.csv](m2-cut-default-20261004.tar.gz.002.csv), [m2-cut-default-20261004.tar.gz.003.csv](m2-cut-default-20261004.tar.gz.003.csv), [m2-cut-default-20261004.tar.gz.004.csv](m2-cut-default-20261004.tar.gz.004.csv), [m2-cut-default-20261004.tar.gz.005.csv](m2-cut-default-20261004.tar.gz.005.csv), [m2-cut-default-20261004.tar.gz.006.csv](m2-cut-default-20261004.tar.gz.006.csv), [m2-cut-default-20261004.tar.gz.007.csv](m2-cut-default-20261004.tar.gz.007.csv), [m2-cut-default-20261004.tar.gz.008.csv](m2-cut-default-20261004.tar.gz.008.csv), [m2-cut-default-20261004.tar.gz.009.csv](m2-cut-default-20261004.tar.gz.009.csv).
