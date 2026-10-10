# q-kop-post-prefetchw-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-prefetchw-20261003.tar.gz`. Run date 2026-10-03 (name); lane Q; stored allocation 4,120,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The matching-image 999-function cohort was rerun at parent `48632743` with
> the published CPU feature snapshot and lowering table. Three four-vCPU KVM
> batches produced 260 BPF objects and 95 ordinary stock-verifier admissions.
> The published 81-function dead-entry retry ran in a fourth four-vCPU KVM guest:
> 81 BPF objects and six admissions. Thus the full canonical result remains
> **260/999 BPF and 101/999 admitted**, with no codegen, guest-load, admission,
> or first-failure differences from the prior comparable Q round. Raw output is
> under `results/q-kop-post-prefetchw-20261003/`,
> `results/q-kop-post-prefetchw-retry-20261003/`, and the corresponding
> `results/p-kop-opcodes/canonical-post-prefetchw*.log` files. The pinned
> matching guest image predates this descriptor, so no verified BusyBox
> function can be attributed to it. No new composed BusyBox takeover was
> measured. Arena compat isolation is not verification.

From [docs/history/m2-busybox-set-rounds-before-closure-cut.md](../../../docs/history/m2-busybox-set-rounds-before-closure-cut.md):

> - `9185fb2a113a`: compiled **257/999**, stock verified **100/999** (ordinary 257/94; dead-entry retry +0/+6); first failures: unmapped_x86_operation=676, unresolved_external_btf=74, unmapped_inline_asm=57, verifier_pointer_type=33, verifier_invalid_access=31, verifier_unknown_opcode=12, verifier_reject=6, backend_select=3, llvm_error=3, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=156, section:.altinstructions=144, opcode:orw=115, opcode:movl=66, opcode:shrl=57 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-p9185-20261003`. Arena compat isolates; it does not verify.
> - `83ce4df89cb2`: compiled **260/999**, stock verified **100/999** (ordinary 260/94; dead-entry retry +0/+6); vs prior +3 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=76, unmapped_inline_asm=57, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, bpf_call_abi=2, libbpf_open_failed=1, llvm_error=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 5 four-vCPU KVM batches; raw `results/m2-canonical-u83ce-20261003`. Arena compat isolates; it does not verify.
> - `c8bd1c71fb58`: compiled **258/999**, stock verified **100/999** (ordinary 258/94; dead-entry retry +0/+6); vs prior -2 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=74, unmapped_inline_asm=57, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=4, bpf_call_abi=2, libbpf_open_failed=1, llvm_error=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-lifter-sections-20261003`. Arena compat isolates; it does not verify.
> - `74a0f8c9e3b2` (pass `be605af82a13`, driver `be605af82a13`, sections off): compiled **257/999**, stock verified **100/999** (ordinary 257/94; dead-entry retry +0/+6); vs prior -1 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=73, unmapped_inline_asm=57, verifier_pointer_type=34, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=3, llvm_error=3, bpf_call_abi=2, libbpf_open_failed=1, verifier_timeout=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-latest-pu-20261003`. Arena compat isolates; it does not verify.
> - `49efde9add70` (pass `9099762d212e`, driver `9099762d212e`, sections off): compiled **260/999**, stock verified **100/999** (ordinary 260/94; dead-entry retry +0/+6); vs prior +3 compiled / +0 verified; first failures: unmapped_x86_operation=668, unresolved_external_btf=76, unmapped_inline_asm=64, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, llvm_error=2, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=275, section:.altinstructions=217, opcode:invlpgb=61, opcode:incq=20, section:__ex_table=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-opcodes-20261003`. Arena compat isolates; it does not verify.
> - `af17ef5c0a74` (pass `973a1d470add`, driver `973a1d470add`, sections on, guest features `f8c954dc7b4d`): compiled **260/999**, stock verified **101/999** (ordinary 260/95; dead [context excerpt ends]

Recorded command/input/tool observations:

- `q-kop-post-prefetchw-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-prefetchw-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-post-prefetchw-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `q-kop-post-prefetchw-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `q-kop-post-prefetchw-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-prefetchw-20261003/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `q-kop-post-prefetchw-20261003/inventory/functions.tsv`: numeric.internal_calls.count=20802
- `q-kop-post-prefetchw-20261003/inventory/functions.tsv`: numeric.donor_calls.count=20802
- `q-kop-post-prefetchw-20261003/inventory/functions.tsv`: numeric.indirect_calls.count=20802
- `q-kop-post-prefetchw-20261003/guests/0/qemu-exit-code.txt`: 0
- `q-kop-post-prefetchw-20261003/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `q-kop-post-prefetchw-20261003/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `q-kop-post-prefetchw-20261003/machine-table.tsv`: counts.kind.asm=572
- `q-kop-post-prefetchw-20261003/machine-table.tsv`: counts.kind.intrinsic=2
- `q-kop-post-prefetchw-20261003/machine-table.tsv`: counts.kind.module_asm=384
- `q-kop-post-prefetchw-20261003/machine-table.tsv`: counts.call_kind.call=563
- `q-kop-post-prefetchw-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `q-kop-post-prefetchw-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 94,737 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 75 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- q-kop-post-prefetchw-20261003/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-prefetchw-20261003/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-prefetchw-20261003/guests/1/guest.log: 3702093 bytes of text not read
- q-kop-post-prefetchw-20261003/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-kop-post-prefetchw-20261003.tar.gz.001.csv](q-kop-post-prefetchw-20261003.tar.gz.001.csv), [q-kop-post-prefetchw-20261003.tar.gz.002.csv](q-kop-post-prefetchw-20261003.tar.gz.002.csv), [q-kop-post-prefetchw-20261003.tar.gz.003.csv](q-kop-post-prefetchw-20261003.tar.gz.003.csv), [q-kop-post-prefetchw-20261003.tar.gz.004.csv](q-kop-post-prefetchw-20261003.tar.gz.004.csv), [q-kop-post-prefetchw-20261003.tar.gz.005.csv](q-kop-post-prefetchw-20261003.tar.gz.005.csv), [q-kop-post-prefetchw-20261003.tar.gz.006.csv](q-kop-post-prefetchw-20261003.tar.gz.006.csv), [q-kop-post-prefetchw-20261003.tar.gz.007.csv](q-kop-post-prefetchw-20261003.tar.gz.007.csv), [q-kop-post-prefetchw-20261003.tar.gz.008.csv](q-kop-post-prefetchw-20261003.tar.gz.008.csv), [q-kop-post-prefetchw-20261003.tar.gz.009.csv](q-kop-post-prefetchw-20261003.tar.gz.009.csv), [q-kop-post-prefetchw-20261003.tar.gz.010.csv](q-kop-post-prefetchw-20261003.tar.gz.010.csv).
