# Sequential scalar call packets exhausted the BPF stack

Compiler-owned argument packets for separate calls need not remain live for the whole caller. Without their real lifetime boundaries, exact-trip unrolling can turn sequential temporary storage into a stack-limit failure even though the source call sequence is unchanged.

## What happened

On 2026-10-10 [5c2a8c44](https://github.com/eunomia-bpf/ebpfos/commit/5c2a8c44) replayed WK's frozen `001808Z` recipe for `show_stat`. Two exact-trip unrolls produced 33 scalar packets, each allocated at entry and retained until exit. Call-scoped LLVM lifetime markers restored emission, with maximum stack offset 384 bytes. The existing ABI suite passed. A 24-call/nested-call control that the old pass failed to emit matched 256 separate native/eBPF four-vCPU KVM results after the correction. Original `show_stat` admission and execution remained unmeasured. Evidence: [U report](../../experiments/u-imports/STATUS.md), `results/u-packet-lifetimes-20261010.tar.gz`, retained `summary.json`, and the commit's C++ packet pass and tests.

The same frozen recipe also restores core `event_trace_init_fields`: eleven
packets share a 48-byte area, the complete body reaches an 80-byte stack
offset including its logging path, and code generation emits 221 instructions.
The targeted `perf_event_ksymbol` check remains a stock stack failure: its
source already has overlapping 40-byte record and 512-byte name storage.
Shortening compiler-owned packet lifetimes does not shrink simultaneous
source objects or authorize moving them into shared storage. Both positive
and negative logs are in `results/u-packet-core-replay-20261010.tar.gz`, with
a retained `summary.json`; original-body admission and execution await WK.

The later `bpf_is_state_visited` negative and its distinct measurement trap
are recorded in [module packet counts versus one frame](module-packet-count-versus-frame.md).

The later WK `033216` trial still used the frozen packet plugin (`c9720afb`), so its two stack failures did not test the repair. A two-body host replay with active `035509`’s actual rebuilt recipe (`32997c40` packet plugin) emits both original cached bodies with the same 384/80-byte stack offsets. This is integration/code-generation evidence only; admission and source execution remain unmeasured. Commands, identities and diagnostics: `results/u-packet-wk-integration-20261010.tar.gz`, retained `summary.json`; [two-row extract](../../experiments/u-imports/packet-wk-integration-20261010.csv). Check the actual compiler snapshot before calling a later trial a regression.

## Root cause

On 2026-10-10 [936c15ad](https://github.com/eunomia-bpf/ebpfos/commit/936c15ad) adds WK's own partial `035509` rows to the [integration CSV](../../experiments/u-imports/packet-wk-integration-20261010.csv): `event_trace_init_fields` emits 221 instructions and `show_stat` 1,061, both with verification pending. This corroborates integration in the active compiler snapshot, rather than a completed admission delta or exclusive attribution to the packet repair.

The packets contained only scalar copies, were read-only/noncaptured by the packed callee and loaded at callee entry, yet lacked the lifetime information that would allow sequential stack reuse. This is distinct from allocating a fixed temporary at a dynamic callsite.

## Options and trade-offs

Keeping every packet live is simple and avoids reuse reasoning, but inflated the frame beyond the studied stock limit. Sharing one unqualified slot would be unsafe across overlapping calls. Emitting start/end markers around each eligible call communicates actual nonoverlap to LLVM, with small compiler effort and no intended extra runtime work. Nested and recursive calls retain their own frames. Source-visible, escaping or writable storage cannot inherit this scalar-only argument. The rule fits [Design P2/P3/P4/P9](../design.md), with stock limits unchanged; no runtime speedup or full-image admission gain was claimed.

## Decision and rule location

`idioms/scalar_arg_packets.cpp` emits call-scoped lifetime markers for its compiler-owned scalar packets. [Design Compilation](../design.md) owns faithful ABI lowering; WK must measure the restored original function's admission in its next run.

## Notice it early

Inspect packet count and stack offsets after unrolling, not just each temporary's size. Test sequential, conditional, nested and recursive calls and prove the packet cannot escape before shortening its lifetime.

## Related lessons

[Static helper scratch](static-helper-scratch-allocation.md), [BPF call ABI](bpf-call-abi.md), [call-live spills](px2-call-live-value-spills.md), [stack boundary diagnostics](px2-stack-diagnostic-boundary.md).

The [native scalar-tail rule/CSV](../../experiments/v-verifier/NATIVE-REGISTER-PACKETS-20261014.md) applies the same call-scoped lifetime to packets sent to generated native C entries. The wrapper only reads scalar cells and passes integer values onward, so the packet ends immediately after its call. Pointer tails and tail argument contracts refuse; first-four contracts remain in place. The complete27 regression roots and the4,096-record separate-native comparison use this rule. Source and failed attempts remain in `results/v-native-register-packets-20261014/`.
