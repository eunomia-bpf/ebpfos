# Derived bounds through stock numeric iterators (2026-10-05)

The C++ `p-loop-iterators` pass uses ScalarEvolution's constant maximum
backedge count for one natural loop with a unique preheader, latch and latch
exit. It accepts spans up to the kernel's existing `BPF_MAX_LOOPS` (8,388,608),
not a raised verifier limit. Nested loops, multiple exits and other bound
forms stay unchanged.

The source first iteration and exit predicate remain intact. An eight-byte
`bpf_iter_num` object covers the backedges. Initialization happens in the
preheader, `next` guards each backedge, and both source exit and iterator
exhaustion destroy the object. Affine integer PHIs are reconstructed from
the iterator index using their original initial values, widths and strides.
This preserves the source's state while letting the stock iterator analysis
converge. Keeping a separate incrementing induction counter instead failed
stock admission; that attempt remains in the raw evidence.

Run `p-loop-iterators,p-loop-steps,verify` after section/instruction lowering
and real entry production, before source inlining and ABI packing. The
existing `loop_steps.cpp` plugin exports both passes. `EBPFOS_ROUTE_SYMBOL`
selects the source root; `P_LOOP_ROOT` is the diagnostic override. The step
pass leaves an iterator-transformed root alone, so no iterator scope spans
a continuation yield. For R's existing `steps` configuration, insert:

```json
{
  "stage": "lower",
  "plugins": ["/absolute/build/path/loop-steps.so"],
  "passes": "p-loop-iterators,p-loop-steps,verify"
}
```

Build that plugin with the command in [README.md](README.md). Python only
orchestrates the LLVM invocations and tests; LLVM emits the objects directly.
The step services require the L1 image documented in [DIRECT-SLOT.md](DIRECT-SLOT.md).
Numeric iterators use the stock kernel kfuncs. Alternatively, set
`lowering.loops` to the plugin path in R's configuration; the unified driver
then inserts both loop passes immediately after the lifter, while the real
entry/root relationship still exists and before ABI packing. The standard
`runtime/build_unified_lowering.sh` builds this plugin as `loops.so`.

## Verified result

Clang/LLVM 18.1.3, Linux 7.1.8, four-vCPU KVM, same reused P mechanism image
as the preceding direct-slot check. Image SHA-256:
`20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
The recorded checkout HEAD is newer than this reused image; its identity is
the image hash and the earlier build evidence, not that checkout HEAD.

| Paired fixture | Compiled | Stock admitted | Executed |
| --- | ---: | ---: | --- |
| Original million-iteration loop | 1 | 0 | No; 1,000,001 processed instructions |
| Iterator child | 1 | 1 | 4 calls, one entry each; 72 verifier instructions |
| Iterator parent | 1 | 1 | 4 calls, one entry each; 87 verifier instructions |

Checks compare exact memory and final returns, prelude/completion once,
nested calls, CPU placement, binding leases and stock statistics. The
unchanged resumable fixture also passes again: 280 parent calls / 600 entries
and 600 child calls / 1,200 entries. Native differentials pass 4,000 cases,
including a decreasing affine value and input-dependent termination before
the maximum bound; oversized bounds and multiple exits stay unchanged.

Raw KVM: `results/p-loop-iterators-20261005/paired-index/` and
`steps-regression/`. Native/regression logs:
`results/p-unified-forms-20261005/iterators-native-final2.log` and
`steps-native.log`. The initial out-of-line nullable-pointer rejection and
the nonconverging counter attempt are retained under the same result root.
The passing pair inlines both original and lifted source calls; it does not
claim to solve native pointer admission.

## Main metric

Latest completed R compiler checkpoint:
`results/r-unified-fentry-20261005/summary.json`: **369 / 1,031 built**, 523
link, 95 codegen, 42 entry and 2 lower failures; accepted/loaded/running are
null. R's removal of the native `fentry-call` attribute accounts for the
previous 1 to 369 build improvement. Those 386 `MCInst 26` stops were backend
`FENTRY_CALL`, not unlifted source opcodes.

This loop pass was not enabled in that checkpoint. **No cohort compiled,
admitted or composed increase is measured for this change.** The private
fixture calls above add zero BusyBox substitutions. Remaining inspected
first asm failures are section/user-copy conventions (U) and IRQ/control/TLB
operations (Q). Next: enable the documented passes in R's next unified round
and rank its actual admission failures.

The subsequent [full unified comparison](UNIFIED.md) enables the passes,
repairs an observed cleanup-PHI regression, and measures **778 to 779 compiled**
with no baseline loss. The added compiled root comes from DIV64 frame placement;
stock admission and composed execution remain unmeasured.
