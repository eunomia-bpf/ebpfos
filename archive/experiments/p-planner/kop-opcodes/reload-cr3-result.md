# Current-CR3 reload KOperation, 2026-10-04

Parent commit `1e4cc0c1` and kernel commit `350c7a019` add a nullary typed
KOperation for the MC `MOV64cr` encoding `0f22d8` only when its operand is the
immediately preceding same-block MC `MOV64rc` read of CR3. The compiler
checks that exact SSA use, with no intervening non-debug instruction or other
use. The generated native bytes are `0f20d8 0f22d8 31c0`: read the running
CPU's CR3, write that value back, return zero. An isolated CR3 write remains
`source_proof_required`; CR3 values built from `mm->pgd` in
`switch_mm_irqs_off` remain unmapped.

The generator's nine tests and the positive/negative compiler binding test
pass. With the new descriptor ID, lowering the extracted canonical
`flush_tlb_func` replaces its direct CR3 read/write pair, but still reports
six other unmapped forms. Its original pair and lowered call are recorded in
`results/p-kop-opcodes/reload-cr3-20261004/{source-pair,lowered-pair}.txt`.

The source-lifted fixture loaded under the stock verifier in a real
four-vCPU KVM guest. The verifier accepted the typed reload service, the JIT
contained one generated native sequence, and `BPF_PROG_TEST_RUN` passed 16
rounds on each vCPU. Raw output, source and lowered IR, BPF object, image,
config, and image BTF IDs are at
`results/p-kop-opcodes/reload-cr3-20261004/`. The final guest image SHA-256
is `bbeb2e2953d092696e27089bd2ddedf09d553854943135d59e6c8742b5b66ccd`.
The shared kernel checkout had another workstream's uncommitted
`kernel/ebpfos/function_route.c` while this development image was built;
`shared-build-state.txt` records a post-build hash of that file, not a frozen
source snapshot. The KOperation files were committed and pushed separately
from that edit.

The pinned canonical image does not contain the new descriptor. Its
full-feature 1,031-root rerun at
`results/q-kop-reload-cr3-canonical-fullfeatures-20261004/` has 419 ready
asm rows, the same as the preceding round. First-reason counts remain
`switch_mm_irqs_off` 1, `flush_tlb_kernel_range` 39,
`flush_tlb_mm_range` 47, `flush_tlb_func` 2, `handle_mm_fault` 13, and
`arch_set_user_pkey_access` 10. The three canonical guest batches each booted
four vCPUs. BPF code generation/admission changed 268/94 to 269/95; the sole
new compiled root is `mnt_get_write_access` and the sole new admission is
`d_op_flags`, neither of which contains CR3 asm. **Attributable movement:
zero canonical roots unblocked, zero additional BPF compilations or verifier
admissions.** No new composed BusyBox root was measured from this opcode.
