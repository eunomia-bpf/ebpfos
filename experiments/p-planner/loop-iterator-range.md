# Numeric iterator ranges (2026-10-05)

## Result

Paired replay of R's completed **dd9ff** round: **1,009 cut roots**, the
same final producer recipe, stock tracing entry, exact native addresses and
runtime image. Only the C++ loop plugin changes. LLVM/Clang **18.1.3**;
frozen compiler **eb543980**, kernel source **dd9ff6c42**. Actual guest image
SHA-256: `5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`.

| Metric | R baseline | P replay | Change |
| --- | ---: | ---: | ---: |
| Compiled | 761 | 761 | 0 |
| Stock admitted | 18 | 19 | +1 |
| Bound together | 18 | 19 | +1 |
| Clean running | 16 | 17 | +1 |

**`reusable_anon_vma`** changes from
`invalid unbounded variable-offset read from stack R2` to admitted and
**14 compiled calls / zero fallback** in the composed BusyBox workload.
Every previous admission remains admitted. Of 761 prior objects, 701 remain
byte-identical and 60 change. The only other recorded stock diagnostic change
is an instruction-number change in `chacha_permute`'s terminal store; it
remains rejected. There are no compiled gains or losses.

All 19 admitted objects are reloaded together, using their emitted entries.
The composed run exercises 18 roots, records 2,429 compiled calls and the
existing 17 `sigaction_compat_abi` fallbacks. That root and uncalled
`tracefs_d_revalidate` are excluded from the clean count. BusyBox output equals
native, first divergence is -1, both four-vCPU / 3 GiB KVM exits are zero,
and console recovery is empty. Aggregate call-count differences include
background/coverage variation; the new clean root has 14 actual calls.

## Compiler rule

`bpf_iter_num_next` terminates a loop in the stock verifier, but the integer
loaded through its returned pointer has no scalar range. The pass used that
integer to reconstruct affine source PHIs. In `reusable_anon_vma`, this lost
the bound on an index into a three-element stack array.

The C++ LLVM pass now checks the zero-extended ordinal against ScalarEvolution's
proven maximum backedge count before reconstructing source PHIs or addresses.
The original first iteration, source exit predicates, arithmetic widths,
iterator spans and cleanup remain intact. Real iterator/source traversals
satisfy the check, including a large bound's last partial chunk. This exposes
an actual source bound; it adds no iteration budget or verifier modification.
The emitted array index is 0..2, with a four-byte element stride.

Twelve native fixtures perform **12,000 comparisons**, including the new
three-element volatile 32-bit stack array, descending induction, bypass,
multiple loops and early exits. LLVM verification passes. Twelve large-bound
native cases cover full spans, partial spans and early cleanup. Oversized
unhandled bounds remain unchanged.

## Scope and evidence

Rebuilt all **83** roots whose recorded loop pass used numeric iterators.
The remaining 13 first `bounds_or_loop` rejects include four actual infinite
loop reports (three tree walks and `hrtimer_active`). Persistent loaded-pointer
state and nested resumable loops remain open. Other array/container failures
still need a memory-range or pointer proof; this rule does not establish it.
Remaining architectural assembly belongs to the Q/U work recorded in the
prior opcode residue reports.

R's newer completed round appeared during a 6dff diagnostic rebuild, so the
measurement switched to dd9ff. A preparation-config attempt used the earlier
native-address table; it was discarded before KVM. The final replay uses R's
recorded post-link identities and final recipe. Both host attempts are retained.
Removed product Python generators are neither restored nor called.

Raw: **`results/p-iterator-range-20261005.tar.gz`**: final recipe, patch,
83 build rows/logs, all 761 stock loads, both guests, counters and comparisons,
plus native tests and the discarded host attempts. Large IR/images stay outside
results; completed guest/function outputs and superseded P objects are retired.
