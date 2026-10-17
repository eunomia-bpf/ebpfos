# Masked flag replacement reaches the cut's aggregate boundary

## Question

Can the unchanged generic cut handle `set_dumpable`'s compare/exchange retry
after the already landed atomic lowering and ordinary LLVM optimization?
The preceding proc-name prototype listed this function. Completed WK `163930Z`
records its loop rejection on **846 of 1,012 BusyBox paths**;
[priority.csv](priority.csv) retains that selection.

The earlier atomic-OR prototype measured a different operation. The inode
version prototype tested staged native readers and a scalar admission fixture;
it did not compile this actual aggregate-carrying retry through the shared cut.

## Setup

One recursive extraction reads canonical LLVM 18.1.3 IR in place. Its original
body checks the requested value, reads the flags word once and attempts a
locked compare/exchange. On failure, it uses the returned old word to replace
the two low bits while retaining the rest, and retries. An initial attempt
occurs before the loop. The measured flags displacement is 1,136 bytes.

The saved WK assembly plugin lowers both existing locked compare/exchange
sites to volatile sequentially consistent LLVM atomics. No new operation or
lowering is built. Two cut attempts use the same unchanged
[generic implementation](../integer-parser-verified-steps/shape.cpp): immediately
after lowering, and after ordinary `instcombine`. Private checked read/CAS
adapters retain the operation results; the CAS adapter emits a real stock BPF
atomic compare/exchange. They provide no live `mm_struct` authority.

Separate four-vCPU, 1-GiB KVM guests run 60 stable-input checks of the original
native function and load the uncut eBPF control. The native code retains its
original locked assembly; only tracing-call metadata and the callable name
change. Twelve initial words vary low bits, high bits and mixed patterns;
requested values are 0, 1, 2, 3 and -1. The full private input image is checked.
The BPF control is never executed.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This existing dirty image is distinct from
WK's current L1 image and pristine upstream Linux. Its verifier/JIT and
budgets are unchanged.

## Result

| Form | Measured outcome | Execution |
|---|---|---|
| Landed lowering, unchanged cut | compiler refuses `{i8,i64}` carry | no cut object |
| Lowering plus `instcombine`, unchanged cut | compiler refuses `{i64,i1}` carry | no cut object |
| Uncut eBPF control | infinite loop at instruction 23; 49 processed instructions, five states | unrun |
| Original native body | all 60 stable flags/source-image checks pass | native only |

Both compiler attempts return SIGABRT with `Unsupported carried value`.
Each retains one source loop and one aggregate PHI. `instcombine` changes
the tuple's representation but leaves it an aggregate. The uncut load returns
EINVAL, with the unchanged 1,000,000-instruction limit. There is **no accepted
cut form and no compiled source execution or differential comparison**.

The native checks cover 36 valid-value replacements and 24 unchanged-word
invalid-value controls in the selected canonical body. They establish the
tested stable word operation and neighboring-byte preservation. They do not
test failed CAS schedules, SMP ordering, warning side effects or resumption.
Failed preparation attempts remain recorded.

## Exact shape for U

The initial CAS is outside `.preheader`. Its result enters the retry header's
PHI; a failed retry's edge returns to that same header. The source uses the
success flag to choose the edge and the observed old word to calculate the
next desired word. Those values must retain their source relationship.

The [shared cut](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
demotes cross-block values and PHIs before replacing backedges. Here it creates
an aggregate temporary, then refuses because its fixed cells support pointers
and integers through 64 bits. It stops before writing the transformed module.
**No saved-record layout, phase dispatch or resumption code is emitted.** The
48-byte record belongs only to the uncut diagnostic wrapper. The intended cut
position is the failed retry edge, preserving the CAS-updated old word; the
initial read/CAS must not be replayed after a suspension.

## What it teaches

Atomic lowering and a source loop cut are separate compiler steps. Successful
instruction lowering does not make every carried LLVM type supported. Ordinary
optimization leaves this composite result intact, so the current scalar/pointer
cut is insufficient for this body. Both outcomes must remain visible to U;
native final-word matches supply no evidence for a nonexistent compiled step.

This prototype publishes the boundary without refining carried-state encodings.
No product change, native registration, new KOperation, verifier change or
whole-image gain is claimed. Matching-image native-set ranking remains pending.
Next distinct BusyBox candidate: `sane_fdtable_size`'s size rounding and configured limits,
subject to WK re-ranking and existing measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[native controls](native.csv), [summary](summary.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-dumpable-flags-20261012-preflight/` and
`-01/` through `-03/`; KVM evidence is in `-03/`.

```sh
python3 experiments/proto/archive/loops/dumpable-flags-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/dumpable-flags-verified-steps/extract.py --raw results/<fresh-run>
```
