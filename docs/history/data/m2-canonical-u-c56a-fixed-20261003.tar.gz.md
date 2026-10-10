# m2-canonical-u-c56a-fixed-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-canonical-u-c56a-fixed-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 149,741,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-rounds-before-closure-cut.md](../../../docs/history/m2-busybox-set-rounds-before-closure-cut.md):

> - `9185fb2a113a`: compiled **257/999**, stock verified **100/999** (ordinary 257/94; dead-entry retry +0/+6); first failures: unmapped_x86_operation=676, unresolved_external_btf=74, unmapped_inline_asm=57, verifier_pointer_type=33, verifier_invalid_access=31, verifier_unknown_opcode=12, verifier_reject=6, backend_select=3, llvm_error=3, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=156, section:.altinstructions=144, opcode:orw=115, opcode:movl=66, opcode:shrl=57 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-p9185-20261003`. Arena compat isolates; it does not verify.
> - `83ce4df89cb2`: compiled **260/999**, stock verified **100/999** (ordinary 260/94; dead-entry retry +0/+6); vs prior +3 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=76, unmapped_inline_asm=57, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, bpf_call_abi=2, libbpf_open_failed=1, llvm_error=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 5 four-vCPU KVM batches; raw `results/m2-canonical-u83ce-20261003`. Arena compat isolates; it does not verify.
> - `c8bd1c71fb58`: compiled **258/999**, stock verified **100/999** (ordinary 258/94; dead-entry retry +0/+6); vs prior -2 compiled / +0 verified; first failure [context excerpt ends]

Recorded command/input/tool observations:

- `m2-canonical-u-c56a-fixed-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-u-c56a-fixed-20261003/guests/1/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-u-c56a-fixed-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-canonical-u-c56a-fixed-20261003/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m2-canonical-u-c56a-fixed-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `m2-canonical-u-c56a-fixed-20261003/ready-koperations/classes.tsv`: rows=62
- `m2-canonical-u-c56a-fixed-20261003/ready-koperations/classes.tsv`: counts.status.ready=47
- `m2-canonical-u-c56a-fixed-20261003/ready-koperations/classes.tsv`: counts.status.descriptor_needed=11
- `m2-canonical-u-c56a-fixed-20261003.tar.gz:artifact-counts`: member_bytes=418247939
- `m2-canonical-u-c56a-fixed-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=20
- `m2-canonical-u-c56a-fixed-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=942

The extract contains 110,212 observation/field/table rows from 33 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,145 regular files and read 95 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-canonical-u-c56a-fixed-20261003/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-u-c56a-fixed-20261003/section-features.tsv: 318 rows disagree with the table header
- m2-canonical-u-c56a-fixed-20261003/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-canonical-u-c56a-fixed-20261003.tar.gz.001.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.001.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.002.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.002.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.003.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.003.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.004.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.004.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.005.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.005.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.006.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.006.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.007.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.007.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.008.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.008.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.009.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.009.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.010.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.010.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.011.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.011.csv), [m2-canonical-u-c56a-fixed-20261003.tar.gz.012.csv](m2-canonical-u-c56a-fixed-20261003.tar.gz.012.csv).
