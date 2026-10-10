# i-indirect-20261003.tar.gz

Recorded 2026-10-10 from `results/i-indirect-20261003.tar.gz`. Run date 2026-10-03 (name); lane I; stored allocation 223,420,416 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-999-cohort.md](../../../docs/history/m2-busybox-set-999-cohort.md):

> | Landing / mode | BPF compiled | Stock verifier admitted | First failures and raw evidence |
> | --- | ---: | ---: | --- |
> | `c7172f31fc4a` standard closure, guest features `f8c954dc7b4d` | 260/999 | 101/999 | x86 671, external BTF 75, inline asm 61, pointer type 34, invalid access 31, unknown opcode 12, reject 6, LLVM 3, call ABI 2, libbpf open 1, memcpy 1, backend 1; x86 split, 75-hub table (54 own / 617 callee); `results/m2-canonical-u-c717-20261003` |
> | `677feac12fd3` lane I typed dispatch on frozen control | 276/999 | 109/999 | x86 676, libbpf open 77, inline asm 42, invalid access 38, pointer type 36, reject 8, external BTF 7, LLVM 3, backend 2, libbpf load 1; x86 split, 79-hub table from its frozen control preflight (56 own / 620 callee); `results/i-indirect-20261003/step5` |

From [docs/history/m2-busybox-set-rounds-before-closure-cut.md](../../../docs/history/m2-busybox-set-rounds-before-closure-cut.md):

> - `9185fb2a113a`: compiled **257/999**, stock verified **100/999** (ordinary 257/94; dead-entry retry +0/+6); first failures: unmapped_x86_operation=676, unresolved_external_btf=74, unmapped_inline_asm=57, verifier_pointer_type=33, verifier_invalid_access=31, verifier_unknown_opcode=12, verifier_reject=6, backend_select=3, llvm_error=3, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=156, section:.altinstructions=144, opcode:orw=115, opcode:movl=66, opcode:shrl=57 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-p9185-20261003`. Arena compat isolates; it does not verify.
> - `83ce4df89cb2`: compiled **260/999**, stock verified **100/999** (ordinary 260/94; dead-entry retry +0/+6); vs prior +3 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=76, unmapped_inline_asm=57, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, bpf_call_abi=2, libbpf_open_failed=1, llvm_error=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 5 four-vCPU KVM batches; raw `results/m2-canonical-u83ce-20261003`. Arena compat isolates; it does not verify.
> - `c8bd1c71fb58`: compiled **258/999**, stock verified **100/999** (ordinary 258/94; dead-entry retry +0/+6); vs prior -2 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=74, unmapped_inline_asm=57, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=4, bpf_call_abi=2, libbpf_open_failed=1, llvm_error=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-lifter-sections-20261003`. Arena compat isolates; it does not verify.
> - `74a0f8c9e3b2` (pass `be605af82a13`, driver `be605af82a13`, sections off): compiled **257/999**, stock verified **100/999** (ordinary 257/94; dead-entry retry +0/+6); vs prior -1 compiled / +0 verified; first failures: unmapped_x86_operation=676, unresolved_external_btf=73, unmapped_inline_asm=57, verifier_pointer_type=34, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=3, llvm_error=3, bpf_call_abi=2, libbpf_open_failed=1, verifier_timeout=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=255, section:.altinstructions=165, opcode:shrl=81, opcode:invlpgb=61, opcode:incq=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-latest-pu-20261003`. Arena compat isolates; it does not verify.
> - `49efde9add70` (pass `9099762d212e`, driver `9099762d212e`, sections off): compiled **260/999**, stock verified **100/999** (ordinary 260/94; dead-entry retry +0/+6); vs prior +3 compiled / +0 verified; first failures: unmapped_x86_operation=668, unresolved_external_btf=76, unmapped_inline_asm=64, verifier_pointer_type=35, verifier_invalid_access=30, verifier_unknown_opcode=12, verifier_reject=6, backend_select=2, llvm_error=2, bpf_call_abi=2, libbpf_open_failed=1, builtin_memcpy=1; x86 opcode/section split: section:.smp_locks=275, section:.altinstructions=217, opcode:invlpgb=61, opcode:incq=20, section:__ex_table=20 (all); 4 four-vCPU KVM batches; raw `results/m2-canonical-opcodes-20261003`. Arena compat isolates; it does not verify.
> - `af17ef5c0a74` (pass `973a1d470add`, driver `973a1d470add`, sections on, guest features `f8c954dc7b4d`): compiled **260/999**, stock verified **101/999** (ordinary 260/95; dead [context excerpt ends]

Recorded command/input/tool observations:

- `i-indirect-20261003/fixture-full-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026
- `i-indirect-20261003/fixture-extracted-query-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026
- `i-indirect-20261003/fixture-nested-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00253-ge2aef8187f19-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #85 SMP PREEMPT_DYNAMIC Sat Oct  3 20:06:34 UTC 2026
- `i-indirect-20261003/fixture-kvm-status-live/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `i-indirect-20261003/fixture-kvm/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `i-indirect-20261003/fixture-kvm-status-error/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `i-indirect-20261003/fixture-kvm-status-final/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `i-indirect-20261003/fixture-kvm-terminator/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `i-indirect-20261003/fixture-extracted-query-kvm/guest.log`: libbpf: BTF loading error: -EINVAL
- `i-indirect-20261003/fixture-nested-kvm/guest.log`: libbpf: BTF loading error: -EINVAL
- `i-indirect-20261003/fixture-kvm-status-live/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `i-indirect-20261003/fixture-kvm-status-live/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `i-indirect-20261003/fixture-full-kvm/guest.log`: [    0.000000] Command line: console=ttyS0 panic=-1 init=/init nokaslr
- `i-indirect-20261003/fixture-full-kvm/guest.log`: [    0.022761] Kernel command line: console=ttyS0 panic=-1 init=/init nokaslr
- `i-indirect-20261003/fixture-full-kvm/guest.log`: processed 44 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `i-indirect-20261003/fixture-full-kvm/guest.log`: INDIRECT_TEST_RUN case=0 error=0
- `i-indirect-20261003/fixture-full-kvm/guest.log`: INDIRECT_RUN case=0 retval=0 result=24 native_calls=0
- `i-indirect-20261003/fixture-full-kvm/guest.log`: INDIRECT_TEST_RUN case=1 error=0
- `i-indirect-20261003/step5/coverage.tsv`: counts.first_failure.backend_select=2
- `i-indirect-20261003/step5/coverage.tsv`: counts.first_failure.verifier_reject=8
- `i-indirect-20261003/step5/coverage.tsv`: counts.first_failure.libbpf_load_failed=1
- `i-indirect-20261003/step5/coverage.tsv`: numeric.internal_calls.count=999
- `i-indirect-20261003/step5/coverage.tsv`: numeric.donor_calls.count=999
- `i-indirect-20261003/step5/coverage.tsv`: numeric.indirect_calls.count=999

The extract contains 392,785 observation/field/table rows from 38 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 257 regular files and read 204 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- i-indirect-20261003/incomplete-step6-full-catalog/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-indirect-20261003/incomplete-step6-full-catalog/canonical-candidate-sizes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-indirect-20261003/step3/guests/1/guest.log: 3890690 bytes of text not read
- i-indirect-20261003/step3/canonical-candidate-sizes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-indirect-20261003/step4/guests/1/guest.log: 5000649 bytes of text not read
- i-indirect-20261003/step4/canonical-candidate-sizes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-indirect-20261003/step2/guests/1/guest.log: 5258629 bytes of text not read
- i-indirect-20261003/step2/guests/2/guest.log: 3027017 bytes of text not read

13 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [i-indirect-20261003.tar.gz.001.csv](i-indirect-20261003.tar.gz.001.csv), [i-indirect-20261003.tar.gz.002.csv](i-indirect-20261003.tar.gz.002.csv), [i-indirect-20261003.tar.gz.003.csv](i-indirect-20261003.tar.gz.003.csv), [i-indirect-20261003.tar.gz.004.csv](i-indirect-20261003.tar.gz.004.csv), [i-indirect-20261003.tar.gz.005.csv](i-indirect-20261003.tar.gz.005.csv), [i-indirect-20261003.tar.gz.006.csv](i-indirect-20261003.tar.gz.006.csv), [i-indirect-20261003.tar.gz.007.csv](i-indirect-20261003.tar.gz.007.csv), [i-indirect-20261003.tar.gz.008.csv](i-indirect-20261003.tar.gz.008.csv), [i-indirect-20261003.tar.gz.009.csv](i-indirect-20261003.tar.gz.009.csv), [i-indirect-20261003.tar.gz.010.csv](i-indirect-20261003.tar.gz.010.csv), [i-indirect-20261003.tar.gz.011.csv](i-indirect-20261003.tar.gz.011.csv), [i-indirect-20261003.tar.gz.012.csv](i-indirect-20261003.tar.gz.012.csv), [i-indirect-20261003.tar.gz.013.csv](i-indirect-20261003.tar.gz.013.csv), [i-indirect-20261003.tar.gz.014.csv](i-indirect-20261003.tar.gz.014.csv), [i-indirect-20261003.tar.gz.015.csv](i-indirect-20261003.tar.gz.015.csv), [i-indirect-20261003.tar.gz.016.csv](i-indirect-20261003.tar.gz.016.csv), [i-indirect-20261003.tar.gz.017.csv](i-indirect-20261003.tar.gz.017.csv), [i-indirect-20261003.tar.gz.018.csv](i-indirect-20261003.tar.gz.018.csv), [i-indirect-20261003.tar.gz.019.csv](i-indirect-20261003.tar.gz.019.csv), [i-indirect-20261003.tar.gz.020.csv](i-indirect-20261003.tar.gz.020.csv), [i-indirect-20261003.tar.gz.021.csv](i-indirect-20261003.tar.gz.021.csv), [i-indirect-20261003.tar.gz.022.csv](i-indirect-20261003.tar.gz.022.csv), [i-indirect-20261003.tar.gz.023.csv](i-indirect-20261003.tar.gz.023.csv), [i-indirect-20261003.tar.gz.024.csv](i-indirect-20261003.tar.gz.024.csv), [i-indirect-20261003.tar.gz.025.csv](i-indirect-20261003.tar.gz.025.csv), [i-indirect-20261003.tar.gz.026.csv](i-indirect-20261003.tar.gz.026.csv), [i-indirect-20261003.tar.gz.027.csv](i-indirect-20261003.tar.gz.027.csv), [i-indirect-20261003.tar.gz.028.csv](i-indirect-20261003.tar.gz.028.csv), [i-indirect-20261003.tar.gz.029.csv](i-indirect-20261003.tar.gz.029.csv), [i-indirect-20261003.tar.gz.030.csv](i-indirect-20261003.tar.gz.030.csv), [i-indirect-20261003.tar.gz.031.csv](i-indirect-20261003.tar.gz.031.csv), [i-indirect-20261003.tar.gz.032.csv](i-indirect-20261003.tar.gz.032.csv), [i-indirect-20261003.tar.gz.033.csv](i-indirect-20261003.tar.gz.033.csv), [i-indirect-20261003.tar.gz.034.csv](i-indirect-20261003.tar.gz.034.csv), [i-indirect-20261003.tar.gz.035.csv](i-indirect-20261003.tar.gz.035.csv), [i-indirect-20261003.tar.gz.036.csv](i-indirect-20261003.tar.gz.036.csv), [i-indirect-20261003.tar.gz.037.csv](i-indirect-20261003.tar.gz.037.csv), [i-indirect-20261003.tar.gz.038.csv](i-indirect-20261003.tar.gz.038.csv), [i-indirect-20261003.tar.gz.039.csv](i-indirect-20261003.tar.gz.039.csv), [i-indirect-20261003.tar.gz.040.csv](i-indirect-20261003.tar.gz.040.csv).
