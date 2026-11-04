# Scheduler checks with a matched compiler and loading path

## Question

On the newer 778-unit scheduler cut, how many of the 827 original functions
admit when the compiler inserts NULL checks and backedge budgets, compared
with omitting those two passes? The older 118/217 comparison compiled only
562 originals and cannot answer this for the newer compiler.

## Setup

Freeze WK062409Z, compiler `fab7fa73a`, LLVM 18.1.3/BPFv4 and its existing L1
image. Replay all 827 original inputs and the exact 7,019-entry native boundary.
Every compiled checked control must match WK's final source unit byte for byte.
The other form omits only `ebpfos-checked-null-uses` and
`ebpfos-checked-loop-backedges`; retain source checks, source-bound recovery,
typed globals, argument contracts and all other compiler stages.

Link actual compiled providers and generate the same diagnostic caller for
both forms, then load each program in KVM. No source body executes. The checker
and all limits stay unchanged. Programs contain at most 58 functions, below
both upstream's 256 cap and this image's historical 2,048 cap.

## Result

**272/827 original bodies admit with the two check passes, against 150/827
without them: 122 gains, zero losses.** Both forms compile 778. Checked mode
still has 351 rejections, 155 unexamined bodies and 49 uncompiled originals.
Of the gains, 82 are scheduler logic/initialization, 39 trace forwarders and
one an init wrapper. The first proof-form refusals are 115 NULL and seven
loop diagnostics; these are first stops, not independent prices for each pass.

There are 763 fresh loads per form in 24 KVM groups. Complete programs load
131/242 times; named independent body checks give 150/272. The former is not
a replacement count. The earlier **283/827 five-rule census** remains a
separate result with different preparation; do not call 150→283 an isolated
check-pass delta.

[Every original](functions.csv), [counts](counts.csv), [matched gains](gains.csv),
[losses](losses.csv), [all loads](loads.csv), [source controls](source-controls.csv).

Existing KVM instruction fixtures give paired median additions of 0.313 ns
for a NULL check, 0.625 ns for an ordinary word bound, 0.625–1.875 ns for array
selection, and 0.234–1.172 ns for the checked per-CPU selector. Atomic-word net
additions are 0–0.078 ns after address work also changes. The older iteration
budget measurement is 13.4–24.5 ns over 16–128 iterations on a different image.
These are window averages from separate fixtures, not full scheduler/native
body timings or individual-call tails. [Cost scopes and source tables](cost-scope.csv).

## What it teaches

Checks can discharge a missing NULL or scalar-bound fact. They cannot invent
an object's origin, lifetime, layout, field-write permission or a compatible
caller contract. A loop escape also needs a valid failure/cleanup policy;
this frozen image's terminal escape is not proof of Linux source completion.
The hedge remains partial. Recover real caller bounds where possible, and
retain explicit checks where the verifier still needs them.

The initial readback compared different preparation paths. Fresh controls
correct that comparison; the retained 271/283 reference counts are not the
matched two-pass delta. [Short analysis and handoff for U/V/P/WK](analysis.md).
All prototype code remains here; no product/kernel/verifier/JIT change.

```sh
python3 experiments/proto/archive/typed-memory/sched-matched-proof-checks/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/typed-memory/sched-matched-proof-checks/run.py --out results/<fresh> --stage compile
python3 experiments/proto/archive/typed-memory/sched-matched-proof-checks/run.py --out results/<fresh> --stage prepare --arm proof
python3 experiments/proto/archive/typed-memory/sched-matched-proof-checks/run.py --out results/<fresh> --stage load --arm proof
python3 experiments/proto/archive/typed-memory/sched-matched-proof-checks/run.py --out results/<fresh> --stage prepare --arm control
python3 experiments/proto/archive/typed-memory/sched-matched-proof-checks/run.py --out results/<fresh> --stage load --arm control
python3 experiments/proto/archive/typed-memory/sched-matched-proof-checks/report.py --raw results/<fresh>
```

The runner reads retained WK source archives and its existing offline compiler
cache. Canonical IR/BTF/images stay in place. Compilation may reuse exact cached
pass outputs; every verifier load in this comparison is fresh.


After analysis and CSV push `d9327a3c9`, the completed raw tree was retired
(25,499 files; 1,192,960,000 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
