# An unlocked bit update needed its original carry result

A memory instruction's write and result form one source operation. Replacing an unlocked bit update with a void helper loses its old-bit result; using the locked form instead changes its synchronization and cost. An assembly call without LLVM's side-effect flag can still carry a memory clobber and an observed flag output.

## What happened

On 2026-10-10 [9064e0f8](https://github.com/eunomia-bpf/ebpfos/commit/9064e0f8) found XArray mark helpers returning CF from unlocked BTS/BTR64. `xas_set_mark` used nonvolatile LLVM assembly with a memory clobber. Existing unlocked `bit64` recipes returned zero; locked recipes imposed a stronger memory effect. The C++ MC lowering now binds `local_bit64_carry`, preserving one unlocked instruction and its old bit. An old image cannot satisfy the new operation through the previous void ABI.

Evidence: `results/p-local-carry-20261010.tar.gz`, the [frozen P table](https://github.com/eunomia-bpf/ebpfos/blob/9064e0f8/experiments/p-asm-files/BATCH.md), six host controls, real-BTF binding controls, and 1,024 separate native/eBPF KVM pairs with zero differences. Four original bodies newly compiled, but zero scoped bodies admitted: XArray next rejected a nullable parameter read. The out-of-bounds bit-offset control rejected and never executed. These are different outcomes, not a whole-image gain.

## Root cause

On 2026-10-10 [5690019f](https://github.com/eunomia-bpf/ebpfos/commit/5690019f) extended the same requirement to unlocked BTC64 memory updates: the toggle and original CF, inverted CF or ignored result are selected together through `local_btc64`. One original `input_handle_event` body newly compiled to 439 slots; its load stopped at unresolved `input_handle_abs_event`, with no own-body admission result. The [P table and CSV](../../experiments/p-asm-files/BATCH.md) record 1,024 matching separate native/eBPF KVM pairs, signed/immediate offsets, unaligned words, guards and ignored CF, plus a stock out-of-bounds rejection. The initial wrong execution image rejected before execution and is covered by [descriptor identity](descriptor-id-drift.md). Raw: `results/p-btc-20261010.tar.gz`. This repeats the exact unlocked instruction/result obligation, rather than supplying a general synchronization or speed proof.

The available operation contracts matched neither the source result nor its unlocked memory effect. The earlier eligibility check also required `hasSideEffects`, overlooking the recorded nonvolatile memory-clobber form. Both facts are visible in the corrective MC diff, not inferred from a passing value test alone.

## Options and trade-offs

A void unlocked operation preserves the write but loses Linux's observed old bit. A locked operation can return it but strengthens synchronization and can add contention. A distinct scalar-result contract costs L1/compiler binding work while preserving the exact instruction, source flags and stock bounds checks; rejecting older images is necessary because their operation lacks that meaning. Private scalar lowering can handle proven local storage but does not describe these shared updates. This fits [Design P1/P3/P4](../../docs/design.md); sequential equality does not prove general SMP ordering or performance.

## Decision and rule location

The [MC bit-update pass](../../tools/componentizer/plan/mc_bit_update.h) chooses the result-bearing descriptor from the source outputs. The [KOperation catalog](../../tools/componentizer/plan/koperation_data.h) and pinned L1 describe its exact contract; [Design Compilation](../../docs/design.md) owns faithful per-instruction lowering. Existing void and locked operations retain their meanings.

## Notice it early

Check flag outputs, memory clobbers and actual lock prefixes together. Test both old-bit values, neighboring bytes, out-of-range offsets, and binding against an image without the result-bearing descriptor.

## Related lessons

[Machine effects](machine-flags-and-atomicity.md), [initialized array spans](initialized-array-atomic-span.md), [KOperation result contracts](koperation-scalar-and-irq-token.md), [typed helper versus instruction emission](typed-helper-versus-instruction-emission.md).
