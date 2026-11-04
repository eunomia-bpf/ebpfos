# Checks on one-word Linux globals

## Question

After the827-function explicit-check census, can a bounds check remove the
remaining typed kernel-global word offsets without changing pointer types,
data storage or verifier rules?

## Setup

The C++ [pass](word.cpp) recognizes an eight-byte access through a variable
`i64` index into a real `.ksyms` global whose complete IR allocation is eight
bytes. It checks `index != 0` at the actual memory operation, then uses a
constant-zero address on the normal path. The old variable GEP disappears
only after all its memory uses are replaced. An earlier return without a
load receives no check. Width, volatility, source write metadata and original
Linux storage remain. No state is saved and there is no re-entry.

The failure returns -ERANGE bits in a32–64-bit integer interface, or uses the
image's existing terminal operation for other interfaces/callbacks. Neither
policy establishes caller error propagation or unconditional Linux equality.
Eight host controls cover placement, fixed indices, private/larger storage,
atomic operations, escaping addresses and repeat-pass stability.

All562 compiled scheduler units from the [preceding census](../sched-explicit-checks/README.md)
are inspected. The rule changes43 accesses in38 units and125 linked load
programs. Five retain missing real providers;120 changed programs get fresh
ordinary KVM loads in two groups. Evidence from the437 complete unchanged
programs is reused; no old witness from a changed program supplies credit.
LLVM18.1.3/BPFv4 and frozen1b25d387c compiler tools use the same4523b5a21be1
image and source write table. Canonical IR/BTF/images are read in place.

## Result

**217/827 original bodies now admit, versus215 before this rule and118 in the
paired no-inserted-check control. Two gains, zero losses:** `set_task_cpu` and
`sched_balance_trigger`. Scheduler logic/initialization grows128→130; tracing
counts stay unchanged. Compilation remains562;265 compiler refusals and163
unexamined bodies remain. This is admission, with no scheduler execution or
real-entry switch claim. [Counts](counts.csv), [all827 functions](functions.csv).

Of the38 changed units,29 now reject a later nullable per-CPU operand, two
still reject unbounded heap-pointer arithmetic, and five are blocked before
their own check. The CPU-mask bound was real progress but was not their only
missing fact. All source cases/field permissions still receive normal checks.

An actual `__cpu_online_mask` reader compares a checked zero-index caller
contract against the new in-function bound. Both execute index0 and read the
same real kernel bytes. All378 timing windows/48,384 calls match the four-CPU
mask; six extra calls return -ERANGE for1/UINT_MAX. Six two-function program
loads succeed and three invalid zero-index-contract callers refuse. Paired
median addition is **0.625ns/call**, copy medians0.547–0.859ns, paired p950.938ns.
These are128-call batch estimates, not single-call tails or scheduler body
timings. [Samples](cost-samples.csv), [summary](cost-summary.csv).

## What it teaches

The check must test the original index before the access and make the address
constant afterwards. It adds a branch while removing variable address work:
both loaded workers have seven BPF slots, with74→78 JIT bytes. The cost is a
contrast of those forms, not a separate price for one comparison. A declared
zero-index contract removes the branch only when callers actually satisfy it;
the invalid caller is refused for exceeding its declared maximum.

The image retains its historical2,048 subprogram cap versus upstream256; the
new prepared programs have at most36 functions, so this experiment uses no
extra cap. No verifier/JIT/budget/product change. [Short analysis and handoff](analysis.md).
Raw: `results/proto-sched-global-word-checks-20261016-01/`.

```sh
python3 experiments/proto/archive/typed-memory/sched-global-word-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-global-word-checks/controls.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-global-word-checks/run.py --out results/<fresh> --stage shape
python3 experiments/proto/archive/typed-memory/sched-global-word-checks/run.py --out results/<fresh> --stage prepare
python3 experiments/proto/archive/typed-memory/sched-global-word-checks/run.py --out results/<fresh> --stage load
python3 experiments/proto/archive/typed-memory/sched-global-word-checks/cost.py --out results/<fresh>
python3 experiments/proto/archive/typed-memory/sched-global-word-checks/report.py --raw results/<fresh>
```

Raw retirement (October16): this completed run's raw tree has been removed
after its analysis and CSV were pushed. Source and extracts remain; see the
[retirement record](../sched-percpu-operand-checks/retirement.md). Earlier raw-retention statements describe
the state at result publication. Rerunning the incremental commands requires
regenerating their earlier-run inputs first.
