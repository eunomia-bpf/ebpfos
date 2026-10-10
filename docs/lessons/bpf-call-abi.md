# Native call ABIs exceeded BPF registers and return forms

An unmodified Linux source prototype need not fit the BPF backend’s callable ABI. Backend failure must be handled in IR without native argument helpers or semantic truncation.

## What happened

[2c4df822](https://github.com/eunomia-bpf/ebpfos/commit/2c4df822) records LLVM’s “stack arguments are not supported” and unsupported aggregate returns. The [U round archive](../history/2026-10-10-u-imports-rounds.md), timespec and return handling, and [V ABI archive](../history/2026-10-10-v-verifier-rounds.md) preserve failures and compiler type propagation. Native wide-ABI retry experiments remain in [historical U records](../history/toolchain-before-end-state/u-imports-native/WIDE-ABI-RETRY.md).

The [2026-10-01–02 whole-kernel record](../history/toolchain-before-end-state/whole-kernel/STATUS.md) audits all 399 ABI-labelled compiler failures: 352 first stack-argument errors, 38 first too-many-argument errors and nine earlier unrelated errors. A same-revision direct-only argument-frame trial emitted 209 of those 399 and admitted 136 in matching-image KVM; the other 50,186 functions were not rerun, so the global total was unchanged. Raw: `results/m2-global-call-abi-20261002/`, `results/m2-defined-abi-20261002/`. The [I Step 10 and Step 22 records](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) further require preserving fastcc, extension attributes and the public versus private call boundary through O2; source-name or argument-count agreement alone did not prevent a miscompile. Their native entry transport is retired, while the compiler ABI obligations remain.


### Bound public aggregate calls (2026-10-10)

Restricting the ordinary inliner to private helpers left the same unsupported
return ABI at calls to strong, bound public definitions. In the focused WK
recipe, `bpf_mkobj_ops` and `make_bad_inode` failed with “only small returns
supported” before the change and emit 174 BPF slots each afterward. The public
aggregate definitions and their source prototypes remain unchanged; their
standalone exports are still unsupported. Existing source-write attribution
follows cloned operations. Weak/preemptable definitions cannot use this rule,
because their call may name a different implementation.

The nested public-helper control matches 4,096 separate native/eBPF KVM pairs,
including volatile writes; its scalar containing global is independently
admitted (38 processed instructions). This is caller admission, not aggregate
export admission. Inlining `tnum_mul` in `adjust_scalar_min_max_vals` instead
exposes a later `__multi3`/aggregate intrinsic failure; it does not make that
body compile. Evidence: [the short type-rule table](../../experiments/v-verifier/WHOLE-IMAGE.md)
and `results/v-pure-results-20261010.tar.gz` (frozen compilers, three selected
Linux bodies, host checks and separate KVM logs). Whole-image deltas await WK.

On 2026-09-21 [57c2acfd](https://github.com/eunomia-bpf/ebpfos/commit/57c2acfd) extracted copy_strings with its ordinary (i32, ptr, ptr) ABI while the component kernel entry supplied only R1 pointing to a 304-byte frame. The first instruction failed R3 !read_ok. A frame adapter and actual pseudo-call-derived func_info moved the four-vCPU diagnostic to a later 507,983-instruction loop-complexity rejection. This was correction of an entry ABI mismatch, not stock admission of copy_strings or authorization for a native bridge. The final 09-29/30 chain remained nine frames against eight; [e40a3a1](https://github.com/eunomia-bpf/ebpfos/commit/e40a3a1) rewrote call/jump structure but had only a host EPERM attempt, not a passing stock KVM gate.

## Root cause

BPF calls pass at most five register arguments on the studied backend; Linux’s native calling convention can use more and return aggregates. Inference: representing the IR prototype as if native ABI support transferred directly to BPF created the mismatch.

## Options and trade-offs

Inlining avoids some ABI boundaries but enlarges bodies and couples verification. Generic typed packets or output storage can preserve argument/result values, with extra loads and lifetime obligations. Native slot helpers are convenient but excluded. Compiler lowering must preserve widths, pointers, layout and ordering, then demonstrate stock acceptance and differential behavior; this costs effort but fits P2/P4/P6.

## Decision and rule location

[Design Compilation](../design.md) requires generic C++ rules; Not part of the design excludes native argument/result bridges. Pointer-return globals have a separate stock restriction.

## Notice it early

Inventory argument count and aggregate/pointer returns before codegen. Test signedness, packed layouts and actual caller/callee data flow.

## Related lessons

[pointer return globals](pointer-return-globals.md), [native caller bridges](native-caller-bridges.md), [debug type recovery](debug-type-recovery.md).
