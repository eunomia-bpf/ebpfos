# Source bounds at constant callers

Raw: `results/u-loop-caller-ranges-20261013/`, compressed.
[Extract](finite-loop-calls-20261013.csv), [runner](finite-loop-calls-20261013.py).

The compiler now inlines a direct call when its actual integer constants let
LLVM prove small bounds for every natural loop in the callee. The general
function keeps its original interface and body. After ordinary optimization,
the compiler exposes those source bounds and uses LLVM's ordinary unrolling
where the resulting code is small. WK's next preparation includes the rule;
this step establishes **zero new original-function admissions** and no
BusyBox closure gain yet. The six-function check retains the previous
`_find_last_bit` admission and five rejections.

| Rule / measurement | Functions newly admitted | Differential test |
|---|---|---|
| Constant-argument inlining with proved source bounds | 0 measured originals; 20 source call sites have finite bounds after literal substitution, before native-set filtering and full preparation | Actual Linux bitmap bodies: 2,048 complete BPF entries / 12,288 source-call results match a separate native Linux guest; all input words and guards unchanged |
| Six original functions, one grouped KVM run | Previous `_find_last_bit` admission retained; five still reject | Load only; all six objects and field tables equal the previous scalar-step artifacts |
| Host compiler controls | Diagnostics only | 4,096 call/effect comparisons, 2 NULL comparisons, 7,086 wrapping shift comparisons; general/wrapping/opaque callers remain unchanged |

Manual checked annotations **+0 / total 1**. No new non-null argument or field
fact, KOperation, native-set entry, kernel change or verifier budget.

## What the image can prove

Two read-only C++ queries read the canonical linked image in place. This was
source analysis, not a whole-image compilation or load batch. `_find_next_bit`
has 51 direct call sites and another use outside direct calls;
`_find_next_zero_bit` has 20 direct sites and another such use. LLVM's source
range analysis leaves 34 and 9 extents, respectively, above `UINT32_MAX`.
Consequently this evidence cannot establish a small maximum for either
original interface. No argument maximum is emitted.

Literal substitution supplies a finite maximum at 12 next-bit calls and
8 next-zero-bit calls, from 1 to 256 backedges. Examples include the existing
1,024-bit per-CPU block scans and 4,094-bit TLB bitmap scan. These are source
opportunities, not twenty measured admissions or twenty confirmed transformed
sites in WK's declared-native preparation. Ordinary unrestricted callers still
use the general function. The source index can wrap for unrestricted extents;
that remains an unresolved bound rather than a compiler timeout.

## Compiler rule and soundness

`tools/componentizer/idioms/finite_loop_calls.h` uses LLVM's inliner, loop
analysis, ScalarEvolution, value-range analysis and unroller. Selection requires
an exact ordinary direct-call prototype and calling convention, a
noninterposable defined callee, no varargs, musttail, operand bundles,
convergent or nonduplicable call, and no direct recursion. A trial clone
substitutes only actual integer literals; the original callee is never edited.
Every natural loop must then have an unpredicated constant maximum no greater
than 1,024. The 192-instruction callee limit selects code size. These limits
select transformations; they never terminate a source operation.

Inlining reuses the already evaluated actual operands and preserves the source
body, exits, objects and execution context. A function marker records only that
inlining occurred. It is not a permission or a bound. The late pass obtains new
proofs after optimization. For a conditional latch with a unique preheader and
an outside exit, it numbers header visits from zero and adds `k < B` to the
source backedge condition, where LLVM proved at most B backedges. No defined
source path takes a backedge at k=B, so the predicate is redundant. Unknown
bounds remain unchanged. Proofs are collected before editing the loops.

Small innermost loops also use LLVM's upstream unroller with B+1 visits and a
4,096-instruction code-size allowance per loop. Every early exit and memory
operation remains part of the source flow. Nonduplicable/convergent operations
exclude unrolling. Larger forms retain their loops; the host's larger control
exercises that path. The pass changes no verifier analysis or limit.

An unsigned comparison of a shifted index is normalized exactly:
`(x << s) < N` is equivalent to
`(x & (2^(w-s)-1)) < ceil(N / 2^s)` for positive constant N and a w-bit x.
The mask preserves wrapping inputs. It is omitted only when LLVM's known bits
or source range at that comparison proves the high bits zero. The independent
byte/full-width controls compare both compiled forms at wrap boundaries.
This grants no pointer bounds, nullability, lifetime or write authority.

WK applies the inliner during image call preparation, before extracting
function units, so caller dependencies reflect the compiled calls. It applies
the bound/unrolling pass after ordinary optimization, which can otherwise
remove a redundant predicate. Existing cache tests now include this compiler
plugin and verify that changing it invalidates preparation: 37 cache and
4 pipeline controls pass. Earlier bounded-callback controls also pass.

## Failures retained and fixed

The initial fixed-caller fixture still failed a map access at 34,234 processed
instructions. Code generation advanced a pointer separately from the bounded
index. Unrolling exposed each source access, but the shifted guard still failed
to narrow the address index (23,615 processed). Exact guard normalization with
its required wrap mask retained another rejection (23,761). Following the
actual source range lets the final form compare the same unmasked small index
used for the address. All failed loads remain compressed; none executed.

The final verbose object reached the named fixed-caller success at 60,550
processed instructions but returned ENOSPC with its 8 MiB log. An identical
object at level 1 loaded, then `BPF_PROG_TEST_RUN` returned EINVAL before any
case executed. The fixture had omitted the existing `ebpfos-abi-debug` pass.
Its internal, argument-eliminated helper still had a global source debug
scope. The existing pass reports `abi_debug_linkage fixed_bitmap_calls static`.
Adding that actual compiler stage repairs execution. `.text` (7,392 bytes) and
`syscall` (24 bytes) are byte-identical across that debug repair; raw section
hashes retain the comparison. The exact kernel reason for the earlier EINVAL
was not instrumented. The stale global description and its repair are observed;
no larger test context or new kernel rule is used.

Final level-1 load checks the static helper in entry context: **67,283 processed,
6,876 total / 535 peak states**. It executes all 2,048 entries, comparing both
bitmap operations at extents 63, 235 and 1,024. Cases include empty/full/single-bit
and random maps, word boundaries, starts beyond each extent and `UINT64_MAX`.
Each entry completes all six source calls. Results and every input/guard word
match the separate native guest and the executor's independent linear scan.
These are private valid arrays, not installed kernel bitmaps or BusyBox boot.

## Grouped original check

| Function | Object slots | Verdict | Processed instructions |
|---|---:|---|---:|
| `_find_last_bit` | 242 | admitted, real globals checked | 505 |
| `_find_next_zero_bit` | 147 | infinite loop | 66 |
| `pcpu_chunk_refresh_hint` | 341 | infinite loop | 53 |
| `ktime_get_coarse_real_ts64_mg` | 56 | infinite loop | 57 |
| `strcmp` | 37 | infinite loop | 37 |
| `__lookup_mnt` | 70 | infinite loop | 117 |

One four-CPU / 4 GiB KVM guest checked the group. All object and field-table
bytes equal the previous scalar-step check; the new rule did not qualify
these general entries. The five unresolved cases need caller/object extents,
allocator output progress, retry completion or list lifetime/progress facts.
The whole-image field tables remain conservative. No U regression is attributed
by WK's latest completed loss triage; all 88 losses were assigned to V.

LLVM/Clang 18.1.3. L1 image SHA256 `11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`;
separate canonical native image `b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Execution guests use four CPUs / 1 GiB. Compiler headers, selected source units,
objects, executors and all attempts are retained compressed; canonical IR, BTF
and images are referenced in place. WK alone measures containing admission,
closure and BusyBox path counts. No full batch was run by U.
