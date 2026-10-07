# Implementation TODO

The one current TODO for the end state in [`design.md`](design.md). Work that
existed only to mix native Linux and eBPF at run time is removed (see
"Not part of the design" there); its record is in
[`history/2026-10-06-implementation-before-end-state.md`](history/2026-10-06-implementation-before-end-state.md).
Raw evidence goes under `results/<run>/` (untracked).

## Goal

The minimal kernel that runs BusyBox, compiled automatically from unmodified
Linux source into verified eBPF components, boots and runs BusyBox with no
native kernel code except KOperations; then larger configurations.

## Headline

Share of the configuration's kernel functions whose entire call closure is
compiled and admitted by the stock verifier with no external native
dependency (closure-complete), reported in
`experiments/m2-busybox-set/STATUS.md`; then whether the kernel boots and runs
BusyBox as eBPF.

## Current phase: idiom designs before rollout

1. **Idiom census** (done, `experiments/m2-busybox-set/IDIOMS.md`): the
   blocking idioms of every function; coverage is counted closure-complete.
2. **Idiom designs, each proven before rollout** (`docs/idioms/`): the
   end-state lowering of each idiom to a form the stock verifier understands,
   its soundness argument and limits, and closure tests: a small function
   closure compiled and admitted, exercised in KVM by an eBPF test driver, and
   compared with native Linux run separately on the same inputs.
3. **One complete component closure first**, then the whole configuration.

## Lanes

| Lane | Model | Work | Oracle |
|---|---|---|---|
| U | assistant (assistant model) | Remove transitional code (inventory first in `docs/history/2026-10-06-transitional-removal.md`), then effect idiom designs (locking, allocation and ownership, reference counts, field writes) in end-state form | Removal list and passing build/tests; closure tests per idiom |
| V | assistant (assistant model) | Type idiom designs (lists and container-of, per-CPU, RCU, user copies, tagged pointers, unions/bitfields); full-window scalar bounds fixed, now RCU read-side closure then user-memory closure | Closure tests per idiom |
| M2 | assistant (assistant model) | Closure-complete measurement and component-switching safety design | STATUS.md headline; switching model and closure tests |
| RW1 | assistant (assistant model, web search) | Related work: live update and hot-swappable OS components | `docs/related-work/live-update.md` with citations |
| RW2 | assistant (assistant model, web search) | Related work: safe extensibility, verification, compartmentalization, specialization | `docs/related-work/extensibility-and-specialization.md` |
| RW3 | assistant (assistant model, web search) | New capabilities that were not possible before, ranked; recommends the paper's core | `docs/related-work/new-capabilities.md` |
| OM1 | contributor (local-large, local-small subagents) | Effect ledger catalog: paired kernel registration operations in the BusyBox configuration | `docs/idioms/effect-ledger-catalog.md` |
| OM2 | contributor (local-large, local-small subagents) | Trusted primitive candidates: operations whose safety rests on a global invariant | `docs/idioms/trusted-primitive-candidates.md` |
| SC | assistant | Static calls: [374 keys/602 calls](../experiments/sc-static-calls/DISCOVERY.md), typed bindings; [53 functions leave unavailable bodies](../experiments/sc-static-calls/MEASUREMENT.md), correcting 4,998; [1,024 KVM cases match](../experiments/sc-static-calls/CLOSURE-TEST.md). Indirect calls: [3,468 sites/1,557 callback fields](../experiments/sc-static-calls/INDIRECT.md); [source argument/return effects close 23 sites](../experiments/sc-static-calls/SOURCE-EFFECTS.md); C++ dispatch lowers 21 and encodes 14 private callback parameters, with typed producer/writer/reader dependencies and [66 field-copy effects](../experiments/sc-static-calls/FIELD-EFFECTS.md), including closed copy cycles; [eight functions leave the barrier: seven reach unavailable bodies, one awaits admission](../experiments/sc-static-calls/INDIRECT-MEASUREMENT.md); [124 object-specific copy summaries](../experiments/sc-static-calls/OBJECT-EFFECTS.md); [7,168 ops/callback/copy KVM cases match](../experiments/sc-static-calls/OPS-CLOSURE-TEST.md). Next: resolve erased write/copy effects, remaining registration flows and compiled runtime publication/rebinding | Saved canonical IR/BTF, M2 graph and separate native/eBPF KVM guests; no canonical field set closed, no configured-source credit, no live runtime switch |
| P-ASM | assistant | File-assembly census and LLVM MC function lifting, ranked by the canonical M2 graph | Separate native/eBPF KVM differential tests and closure-complete measurement |
| P, Q, I, R, S, M3, LK | — | Stopped for the design phase | — |
| contributor duty | contributor (cluster `ebpfos-supervisor`, local-large with local-small subagents only, no assistant) | Differential tests of compiled closures against native Linux run separately | Mismatches reported as defects with the failing input |
