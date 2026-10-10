# m2-canonical-lifter-sections-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-canonical-lifter-sections-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 148,787,200 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-rounds-before-closure-cut.md](../../../docs/history/m2-busybox-set-rounds-before-closure-cut.md):

> - `9185fb2a113a`: compiled **257/999**, stock verified **100/999** (ordinary 257/94; dead-entry retry +0/+6); first failures: unmapped_x86_operation=676, unresolved_external_btf=74, unmapped_inline_asm=57, verifier_pointer_type=33, verifier_invalid_access=31, verifier_unknown_opcode=12, verifier_reject=6, backend_select=3, llvm_error=3, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=156, section:.altinstructions=144, opcode:orw=115, opcode:movl=66, opcode:shrl=57 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-p9185-20261003`. Arena compat isolates; it does not verify.
> - `83ce4df89cb2`: compiled **260/999**, stock verified **100/999** (ordinary 260/94; dead-entry retry +0/+6); vs prior +3 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=76, unmapped_inline_asm=57, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, bpf_call_abi=2, libbpf_open_failed=1, llvm_error=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 5 four-vCPU KVM batches; raw `results/m2-canonical-u83ce-20261003`. Arena compat isolates; it does not verify.
> - `c8bd1c71fb58`: compiled **258/999**, stock verified **100/999** (ordinary 258/94; dead-entry retry +0/+6); vs prior -2 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=74, unmapped_inline_asm=57, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=4, bpf_call_abi=2, libbpf_open_failed=1, llvm_error=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-lifter-sections-20261003`. Arena compat isolates; it does not verify.
> - `74a0f8c9e3b2` (pass `be605af82a13`, driver `be605af82a13`, sections off): compiled **257/999**, stock verified **100/999** (ordinary 257/94; dead-entry retry +0/+6); vs prior -1 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=73, unmapped_inline_asm=57, verifier_pointer_type=34, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=3, llvm_error=3, bpf_call_abi=2, libbpf_open_failed=1, verifier_timeout=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-latest-pu-20261003`. Arena compat isolates; it does not verify.
> - `49efde9add70` (pass `9099762d212e`, driver `9099762d212e`, sections off): compiled **260/999**, stock verified **100/999** (ordinary 260/94; dead-entry retry +0/+6); vs prior +3 compiled / +0 verified; first failures: unmapped_x86_operation=668, unresolved_external_btf=76, unmapped_inline_asm=64, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, llvm_error=2, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=275, section:.altinstructions=217, opcode:invlpgb=61, opcode:incq=20, section:__ex_table=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-opcodes-20261003`. Arena compat isolates; it does not verify.
> - `af17ef5c0a74` (pass `973a1d470add`, driver `973a1d470add`, sections on, guest features `f8c954dc7b4d`): compiled **260/999**, stock verified **101/999** (ordinary 260/95; dead [context excerpt ends]

Recorded command/input/tool observations:

- `m2-canonical-lifter-sections-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-lifter-sections-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m2-canonical-lifter-sections-20261003/btf-retry/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-canonical-lifter-sections-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-canonical-lifter-sections-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-canonical-lifter-sections-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `m2-canonical-lifter-sections-20261003/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m2-canonical-lifter-sections-20261003/ready-koperations/lowering-table.tsv`: counts.kind.asm=572
- `m2-canonical-lifter-sections-20261003/ready-koperations/lowering-table.tsv`: counts.kind.intrinsic=2
- `m2-canonical-lifter-sections-20261003/ready-koperations/lowering-table.tsv`: counts.kind.module_asm=384
- `m2-canonical-lifter-sections-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.call=563
- `m2-canonical-lifter-sections-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.callbr=11
- `m2-canonical-lifter-sections-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.module=384
- `m2-canonical-lifter-sections-20261003/source-p-table.tsv`: counts.kind.asm=572
- `m2-canonical-lifter-sections-20261003/source-p-table.tsv`: counts.kind.intrinsic=2
- `m2-canonical-lifter-sections-20261003/source-p-table.tsv`: counts.kind.module_asm=384
- `m2-canonical-lifter-sections-20261003/source-p-table.tsv`: counts.call_kind.call=563
- `m2-canonical-lifter-sections-20261003/source-p-table.tsv`: counts.call_kind.callbr=11
- `m2-canonical-lifter-sections-20261003/source-p-table.tsv`: counts.call_kind.module=384

The extract contains 169,399 observation/field/table rows from 32 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,135 regular files and read 93 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-canonical-lifter-sections-20261003/ready-koperations/classes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-lifter-sections-20261003/ready-koperations/mc-lifted-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-lifter-sections-20261003/ready-koperations/candidates.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-lifter-sections-20261003/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-lifter-sections-20261003/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-lifter-sections-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-lifter-sections-20261003/guests/1/guest.log: 4827304 bytes of text not read
- m2-canonical-lifter-sections-20261003/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-canonical-lifter-sections-20261003.tar.gz.001.csv](m2-canonical-lifter-sections-20261003.tar.gz.001.csv), [m2-canonical-lifter-sections-20261003.tar.gz.002.csv](m2-canonical-lifter-sections-20261003.tar.gz.002.csv), [m2-canonical-lifter-sections-20261003.tar.gz.003.csv](m2-canonical-lifter-sections-20261003.tar.gz.003.csv), [m2-canonical-lifter-sections-20261003.tar.gz.004.csv](m2-canonical-lifter-sections-20261003.tar.gz.004.csv), [m2-canonical-lifter-sections-20261003.tar.gz.005.csv](m2-canonical-lifter-sections-20261003.tar.gz.005.csv), [m2-canonical-lifter-sections-20261003.tar.gz.006.csv](m2-canonical-lifter-sections-20261003.tar.gz.006.csv), [m2-canonical-lifter-sections-20261003.tar.gz.007.csv](m2-canonical-lifter-sections-20261003.tar.gz.007.csv), [m2-canonical-lifter-sections-20261003.tar.gz.008.csv](m2-canonical-lifter-sections-20261003.tar.gz.008.csv), [m2-canonical-lifter-sections-20261003.tar.gz.009.csv](m2-canonical-lifter-sections-20261003.tar.gz.009.csv), [m2-canonical-lifter-sections-20261003.tar.gz.010.csv](m2-canonical-lifter-sections-20261003.tar.gz.010.csv), [m2-canonical-lifter-sections-20261003.tar.gz.011.csv](m2-canonical-lifter-sections-20261003.tar.gz.011.csv), [m2-canonical-lifter-sections-20261003.tar.gz.012.csv](m2-canonical-lifter-sections-20261003.tar.gz.012.csv), [m2-canonical-lifter-sections-20261003.tar.gz.013.csv](m2-canonical-lifter-sections-20261003.tar.gz.013.csv), [m2-canonical-lifter-sections-20261003.tar.gz.014.csv](m2-canonical-lifter-sections-20261003.tar.gz.014.csv), [m2-canonical-lifter-sections-20261003.tar.gz.015.csv](m2-canonical-lifter-sections-20261003.tar.gz.015.csv), [m2-canonical-lifter-sections-20261003.tar.gz.016.csv](m2-canonical-lifter-sections-20261003.tar.gz.016.csv), [m2-canonical-lifter-sections-20261003.tar.gz.017.csv](m2-canonical-lifter-sections-20261003.tar.gz.017.csv), [m2-canonical-lifter-sections-20261003.tar.gz.018.csv](m2-canonical-lifter-sections-20261003.tar.gz.018.csv), [m2-canonical-lifter-sections-20261003.tar.gz.019.csv](m2-canonical-lifter-sections-20261003.tar.gz.019.csv), [m2-canonical-lifter-sections-20261003.tar.gz.020.csv](m2-canonical-lifter-sections-20261003.tar.gz.020.csv).
