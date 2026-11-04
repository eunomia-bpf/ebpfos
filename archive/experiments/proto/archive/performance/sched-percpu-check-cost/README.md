# Cost of a checked per-CPU array index

## Question

What does the explicit index check from the
[counter-update prototype](../../typed-memory/sched-percpu-array-checks/README.md) cost against
an independently verified caller bound? Does separating the range branch
from element selection make it cheaper?

## Setup

Use the real64-bit per-CPU ADD from `account_system_index_time`, frozen
WK062409Z/`fab7fa73a`, LLVM18.1.3/BPFv4 and unchanged image `4523b5a21be1`.
The C++ fixture retains the original template, instruction, amount, register
constraints and ten BTF-derived counter offsets. The existing write compiler
derives each fixture's ten eight-byte permissions before ordinary loading.
The timing callers and workers compile separately, preserving error-result
uses when the check is inserted.

Compare three global workers with direct BPF calls:

- **Proven bound:** the verifier enforces `arg:max:9`. Select0–8; default9.
- **Checked selector:** select0–9; default returns -ERANGE.
- **Separate guard:** reject unsigned index≥10, then use the bounded selector.

Two KVM runs use indices0/1/4/9, three loaded copies,63 paired rounds,
128 calls/window and rotated order. Seven warmup windows per arm precede
sampling. Every timed ADD receives zero, preserving its counter value by
instruction semantics; ordinary Linux accounting may continue independently.
The fixture returns index+amount, which the caller checks outside the window.
These are instruction fixtures, not execution of the complete Linux body.

## Result

**483,840 timed calls in3,780 windows,78 successful two-function loads,
18 executed -ERANGE controls and6 invalid-bound caller refusals.** Both runs
read back the TSC clocksource before/after; BPF runtime statistics are disabled.

| Index | Checked minus proven, first run | Checked minus proven, comparison run | Separate guard minus proven, comparison run |
|---|---:|---:|---:|
|0|0.313ns|0.625ns|0.859ns|
|1|1.172ns|0.938ns|0.938ns|
|4|0.547ns|0.313ns|0.313ns|
|9|0.234ns|0.313ns|0.859ns|

These are medians of paired128-call averages. Per-copy median additions for
the checked selector span0–1.25ns; paired p95 window-average additions reach
1.258ns. They are not individual-call tails or universal branch costs.
[Summary](summary.csv), [all samples](samples.csv), [loads](loads.csv),
[executed/rejected controls](checks.csv).

The actual loaded worker grows75→79 BPF slots,471→503 JIT bytes and107→113
native instructions. Its decision tree has9→11 static comparisons/tests.
The separate guard uses78 slots/489 JIT bytes/111 native instructions and10
tests. It is smaller but ties or loses against the checked selector in pooled
medians. There are no new BPF spill stores, native calls or loop-state saves.
Each selected path retains one GS-relative ADD. [Loaded code counts](code.csv),
[every native instruction](native-instructions.csv), [source controls](host-controls.csv).

The complete checked scheduler count stays **283/827**, with778 compiled,
337 rejected,158 not reached and49 uncompiled. This cost experiment adds no
original-body admission. The matching WK control admits271 and already uses
NULL/backedge checks. The historical pure proof/check comparison118→217 uses
another compiler and562 compiled units. [Counts](counts.csv),
[separate route scopes](route-comparison.csv).

## What it teaches

An added error case can reshape an entire selector. Removing one comparison
or reducing code size does not guarantee lower measured cost; report the
loaded decision tree and copy variation. Recovering a real caller bound can
remove the rejection path, but this fixture's bound is not an all-caller
Linux proof. Keep the separate guard as an alternative, with no performance
promotion based on its smaller output.

[Short analysis and compiler handoff](analysis.md). No product/kernel/verifier/
JIT/limit change. Every object has only2 checked functions, below both the
image's historical2048 cap and upstream's256 cap. No native-function speed
comparison, source-body timing, activation or BusyBox non-failure is claimed.
Canonical IR/BTF/image remain in place; raw outputs are compressed under
`results/proto-sched-percpu-check-cost-20261016-01/` and `-02/`.

```sh
python3 experiments/proto/archive/performance/sched-percpu-check-cost/run.py --out results/<fresh>
python3 experiments/proto/archive/performance/sched-percpu-check-cost/report.py \
  --initial results/proto-sched-percpu-check-cost-20261016-01 \
  --comparison results/proto-sched-percpu-check-cost-20261016-02
```

The current runner emits all three forms. The first run's earlier two-form
sources are retained with its raw outputs; comparisons are made within each
guest, not by subtracting timings across guests.


After the source, analysis and CSV push `17d2c60b2`, both completed raw trees
were retired under the disk policy. All small extracts remain committed.
[Removed paths, sizes and reader checks](retirement.md).
