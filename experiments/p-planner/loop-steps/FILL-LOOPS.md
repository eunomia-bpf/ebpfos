# Memset loops (2026-10-05)

The C++ lowering uses LLVM 18's
[`expandMemSetAsLoop`](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/Transforms/Utils/LowerMemIntrinsics.cpp#L569)
for dynamic lengths and
constant lengths above 128 bytes. Small constant fills retain their existing
store lowering. The generated loop preserves the original byte count, fill
byte and volatility; the intrinsic is deleted after expansion. Existing
InstCombine normalization and loop passes then analyze the explicit state.
Derivable bounds use stock numeric iterators; an eligible unbounded loop uses
the existing scalar/affine checkpoint form. Loaded pointer state, multiple
resumable loops and live borrowed storage remain unsupported. Source lengths
are not truncated, and no native memset import is introduced.

This targets the largest remaining generic codegen class in P's completed
993-root recipe: nine `unsupported_builtin:memset` failures. The latest R
991-root round instead stops predominantly at `write_ibpb` imports (Q's
instruction/convention area). Its cohort and image differ, so the following
paired measurement is not a gain projected onto that round or the current
1,009-root pin.

## Verification

Six original/lifted native C fixtures pass **60,000 comparisons** with both
current and frozen plugins: variable length, masked length, large aligned
fill, small fill, constant tail and zero fill. Every comparison checks the
complete destination including guard bytes, random signed fill values and
zero/boundary lengths. LLVM verification and direct BPF emission pass.

The nine-root diagnostic builds seven objects. `__x64_sys_prctl` and
`dup_task_struct` clear memset but expose fixed `%cx` constraints. This
diagnostic is followed by the full cohort and actual matching-image KVM runs.

## Paired cohort

Baseline: P `b7473a51`, frozen R 5ed native recipe, LLVM **18.1.3**, **993 roots**.
Only the C++ memset rule changes; all other plugins, cut units, native ABI,
runtime BTF and descriptor mapping retain that recipe.

| Result | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 739 | 746 | +7 |
| Stock admitted | 13 | 13 | 0 |
| Running without fallback | 12 | 12 | 0 |
| Substituted / exercised | 13 / 13 | 13 / 13 | 0 / 0 |

All **746 emitted objects** are attempted in a full stock KVM load, then all
**13 admissions** are substituted/exercised together in one composed guest.
The composed run has **1,268 compiled calls / 17 existing sigaction fallbacks**,
matching stdout and first divergence **-1**. `sigaction_compat_abi` remains
excluded from running. Invocation totals vary; their difference is not a
compiler gain. Both QEMU runs exit zero.

There are no compiled or admitted losses. **725** prior objects are
byte-identical and **14** differ; every prior admission remains byte-identical
with the same verdict. One prior diagnostic changes its local BTF type ID
(`vfs_getattr_nosec`); its rejection class remains unchanged. The lowering
reaches **42 roots / 68 fill intrinsics**, including candidate definitions;
this is readiness, not an admission count.

| Newly compiled root | First admission blocker |
| --- | --- |
| __set_task_comm | __tracepoint_task_rename variable BTF |
| copy_process | __tracepoint_task_newtask variable BTF |
| dup_fd | files_cachep variable BTF |
| expand_files | sysctl_nr_open variable BTF |
| kmem_cache_free_bulk | init_on_free variable BTF |
| mm_alloc | mm_cachep variable BTF |
| prepend | verifier EACCES; log ends at typed-field pointer write |

`prepend` logs `[31] FUNC prepend ... Invalid arg#4` during BTF loading,
then its verifier trace stops at instruction 28, the write to
`prepend_buffer.buf`, after 19 processed instructions. No explicit final
verifier explanation is printed; the raw record retains both diagnostics.

The paired native image SHA-256 is
`9a64073c50455026d8368705c0f8bd7652c2c3b62d93c3ca803075d427bcd876`.
No kernel change or verifier rule/budget change is needed. Raw evidence is
archived as `results/p-memset-20261005.tar.gz`: full build, stock/composed
guests, native tests, object hashes, `comparison.json`, `fill-loops.json` and
reporter output. The nine-root diagnostic is retained as a diagnostic.
Prior evidence is
`results/p-x86-next-20261005.tar.gz`. The retired caller build was deleted;
one kernel variant is retained and large IR/images stay outside results.
No removed Python product generator is restored or called.

Instruction residue is unchanged by this memory-intrinsic rule. The previous
MC inventory reports CLI (32 sites / 30 roots), STI (36 / 28) and FNINIT
(1 / 1), all Q-owned; section and fixed-register conventions stay separately
recorded in [COPY-LOOPS.md](COPY-LOOPS.md). Next: typed persistent pointer
state for tree-walk rejects and the next matching-source unified round;
variable BTF/permissions remain R/V's work.
