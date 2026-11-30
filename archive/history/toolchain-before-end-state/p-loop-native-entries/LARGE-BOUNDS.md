# Large proven bounds with stock iterators (2026-10-05)

For eligible leaf loops with affine integer state, the C++ pass now covers
a constant SCEV maximum backedge count up to
`(1 << 23)^2` using two stock numeric iterators. Each constructor remains
within the stock `1 << 23` span. The first source iteration and all source
exit predicates remain unchanged. The first chunk has ordinal zero; later
chunks come from the outer iterator. Affine integer PHIs are reconstructed
from the combined ordinal, using their original arithmetic width.

The inner iterator is destroyed/reinitialized between chunks. Both are
released on each original source exit and on final exhaustion. A conditional
unique predecessor gets an edge block so initialization runs only when the
source enters its loop. No verifier budgets, analyses or runtime interfaces
change. Bounds beyond this representation remain outside this numeric rule;
the existing resumable-step pass retains its own state/lifetime requirements.

## Why this item

R's completed c58/I native round contains a jump-complexity rejection in
`d_same_name`. LLVM derives **536,870,911** maximum backedges for its
word-comparison loop. The old iterator span rejects that bound; its loaded
pointer snapshots also exclude byte checkpointing. The new rule keeps those
pointers in the same BPF invocation and uses **64 chunks** without persisting
pointer bits. In the matching-image targeted KVM reload, the old complexity
failure becomes **native kfunc permission for proc_sys_compare**, at 714
processed instructions. This advances a failure class, not an admission.

The three tree-removal infinite-loop rejects lack this SCEV bound and still
need typed pointer state for re-entry. IRQ/control instructions and section
conventions stay with Q/U; the prior per-opcode residue table is in
`../x86-tied-move.md`.

## Verification

- **12 native differential cases** compare the original C loop and lifted IR
  on randomized full-width state, including zero/one iteration, both sides of
  8,388,608 and 16,777,216, full completion and early exits after a chunk
  transition. The iterator mock checks simultaneous scope ownership,
  constructor spans and balanced destruction. Prelude/completion effects,
  all final memory and return values match. No preliminary loop-simplify pass
  is needed. LLVM verification and direct BPF emission pass.
- **11,000 existing numeric-iterator cases** pass. A source bound exceeding
  the two-level representation remains unmodified.
- Actual C++ typed/published entry producers run in normal order, followed by
  instruction and loop lowering, on a finite variant of the existing
  source-caller fixture. Stock KVM admission processes **153 instructions**.
  **28 actual native-binding calls on four CPUs / 268,435,516 source loop
  iterations** match the native source, including original caller-PC
  observation. There are **zero fallbacks**, drained invocation counts and
  one lease per logical call. Guest runner and QEMU exit zero. This is a
  fixture execution, not a BusyBox substitution.

Fixture kernel HEAD **a306306fe**, with the recorded concurrent working diff;
image SHA-256
`e6564b5d700351fdc96eaa89050a418fad5e86244861f49379e2fbbc7e15c482`.
One reused `.build/p-loop-kernel` serves the test; no new kernel changes.
Raw `results/p-loop-large-20261005/kvm-final/` records config, runtime BTF
binding, compiler reports, working diff, image identity and console output.
The earlier fixture attempt did not lower its conditional-entry loop and
was stopped before boot; it remains under `kvm/`.

```sh
clang++ -O2 -fPIC -shared tools/componentizer/plan/loop_steps.cpp -o .build/p-loop-large/loops.so $(llvm-config --cxxflags --ldflags --libs core passes analysis) -Wl,-z,defs
python3 tools/componentizer/plan/test_loop_large_iterators.py
python3 tools/componentizer/plan/test_loop_iterators.py
python3 archive/history/retired-experiments/p-planner/source-caller/run-kvm.py .build/p-loop-kernel results/p-loop-large-recheck/ large-iterators
```

## Cohort

| Measured result | Before | After | Change |
| --- | ---: | ---: | ---: |
| Compiled | 730 | 730 | 0 |
| Stock admitted | 12 | 13 | +1 |
| Running without fallback | 11 | 12 | +1 |
| Substituted / exercised | 12 / 12 | 13 / 13 | +1 / +1 |

**name_to_int** is the new admission and running function, clearing the old
8,193-jump complexity rejection. Its **2 compiled calls / zero fallbacks**
execute in the same BusyBox run as every other admission. The run totals
**1,308 compiled calls / 17 fallbacks**, matching stdout and first divergence
**-1**. The existing `sigaction_compat_abi` fallback remains excluded from
running. The call-total difference from R's 1,241 calls is not attributed to
the new function: other invocation counts vary with execution.

All **730 emitted objects** are loaded in a full matching-image KVM guest,
then the **same 13 admitted objects** are substituted together through R's
existing C++ native bindings in one composed guest. Both QEMU runs exit zero;
the composed runner exits zero. All previous admission outcomes remain
unchanged. `d_same_name` advances to `proc_sys_compare` permission rejection.
702 prior objects are byte-identical; all twelve prior admissions belong to
that unchanged group. There are no compiler stage changes, gains or losses.
Twenty-five roots receive 26 large-bound iterator lowerings (one root has two
independent loops); some retain their previous codegen/entry failures. The
complete list is `large-bounds.json`, not a new admission count.

The paired native image SHA-256 is
`9a64073c50455026d8368705c0f8bd7652c2c3b62d93c3ca803075d427bcd876`.
Raw full compiler/stock/composed/reporter evidence is under
`results/p-loop-large-20261005/{5ed-cohort,5ed-stock,composed,report}/`;
`comparison.json` records the before/after result. The baseline is the
recorded R `82dea67e` round in `results/r-unified-5ed-20261005.tar.gz`
and M2's completed 5ed report. It is read as recorded evidence, not replayed
through a removed producer.

The paired full rebuild freezes R's completed **993-function 5ed native
round**: **730 compiled / 12 admitted / 11 running without fallback**.
Only its loop-iterator header changes. Other C++ plugins, source/cut units,
native ABI, runtime BTF and descriptor mapping remain fixed. No deleted
Python producer is used; the retained orchestrator only invokes C++ passes.
The earlier c58 build prefix was interrupted before measurement; it is not
counted as a completed cohort result.

Raw `results/p-loop-large-20261005/` includes the frozen configuration and
baseline compiler/load tables, full rebuild, targeted stock diagnostic,
native regressions and fixture execution. Large images and IR remain outside
results. The current canonical a306 cohort has no fresh composed result;
this paired round is not assigned to it.
