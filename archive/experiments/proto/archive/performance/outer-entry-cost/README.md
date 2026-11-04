# Cost outside randomize_page's inner timer

Question: after correcting the historical HPET/TSC mismatch, how much of an
actual replacement call lies outside its inner timer, and what changes when
its measurement code is removed?

The [preceding study](../bound-entry-cost/README.md) measured clock costs,
body controls and direct binding. It explicitly did not time the complete
original entry path. This prototype adds that missing outer observation.

## Setup

Separate native and compiled KVM guests run RT's original Linux7.1.8 #6
image, SHA256 `ce79bfa9328c654e6c419cf3bc79c91659e4e7bfae683a8b8f137cfa3f31f134`,
Clang/LLD18.1.3, one vCPU/1GiB. Ordinary TSC selection succeeds and remains
selected before/after every phase. The existing function-graph tracer uses
`mono`, maximum depth1, and filters the actual `randomize_page` entry.

Three fresh loads each of two compiled forms execute80 BusyBox `true` execs:
the unchanged original `component19.o` replacement, and a small entry calling
the same retained Linux source body without RT's counters, hold hook,
command-name checks or source timestamps. C++ LLVM linking uses the existing
`bound-entry-cost/shape.cpp`; it preserves the native `get_random_u64` call.
The two compiled forms alternate order across rounds. The separate native
guest runs the original Linux function for three80-exec phases.

Normal verification checks every replacement, with unchanged limits and JIT.
Each program's run counter stays0 before/after timing. After tracing stops,
a separately counted exec increments that same counter to1, then accounting
closes. No BPF accounting clock is in the timed phase. The exact image is read
from its existing compressed archive into anonymous memory, never copied
on disk. No canonical IR or BTF is copied.

The full replacement stores only its first64 inner samples. The table compares
the first64 calls per phase; all80 and the remaining16 are also extracted.
The192 inner records join graph records by actual task ID. No outlier is
discarded. Native/compiled guests have independent random words; this cost
study claims no equality of those words or additional semantic coverage.
The preceding study retains256 exact observed-RNG/result matches.

## Result

All720 outer records complete:480 compiled calls and240 original native calls
run separately. All192 inner samples match an outer task record and fit within
its duration. All six replacements admit: original351 BPF slots/1,756 JIT
bytes/5,761 processed instructions; uninstrumented30 slots/174 JIT bytes/40
processed instructions, under the unchanged1,000,000 processing limit.

| First64 calls per round, median ns | Round0 | Round1 | Round2 |
| --- | ---: | ---: | ---: |
| Original native, with outer graph tracer |800|780|770|
| Compiled without RT measurements, same outer tracer |1,055|1,070.5|1,080|
| Original instrumented replacement, same outer tracer |1,505|1,460|1,470|
| Its inner source timer |120|110|110|

Same-call outer-minus-inner medians are1,390/1,350/1,360ns. This includes
activation, wrapper work outside the inner clocks and outer tracing work;
it is not a pure activation price. Removing the measurement wrapper lowers
the outer median by450/389.5/390ns. The uninstrumented replacement remains
255/290.5/310ns above separately run native code. These are differences of
phase medians, not paired calls or an additive decomposition. The latter gap
includes entry/context work, argument setup, native import and JIT/native
body differences, and tracing interactions. Even the native observed interval
is770–800ns; cold entry calls cannot inherit the preceding hot-loop body's
30–39ns as an exact subtractable constant.

First64 empirical p99s are908–2,262ns native,1,617–5,348ns uninstrumented
compiled, and2,238–2,941ns full compiled. Outliers and small samples prevent
a latency-bound claim. The historical37.5us interval was primarily HPET
instrumentation; it was neither an outer duration nor an activation measure.
Correcting clocks removes that scale but does not make the entry framework free.

## What it teaches / handoff to RT

Measure outside the replacement and disable accounting during timing. Removing
measurement code saves about0.39–0.45us here. The remaining whole-entry gap is
about0.26–0.31us, which should not be assigned wholly to JIT code generation.

The already measured [direct binding](../../native-abi/link-call-directions/README.md) is
the compiler shape to use: verify a typed global and its complete dependencies;
resolve physical argument ABI and imports before publication; patch native
entry sites directly to its JIT address; retain immutable old caller/callee
graphs through external task quiescence. It adds no call-path lock, atomic,
lookup, counter or context-frame adapter and has no measurable hot median
binding cost against a fixed call to the same body. Native imports bind to
ordinary direct calls when the new caller loads. That result covers scalar,
non-sleeping task calls, not arbitrary pointer/helper/sleeping/IRQ contracts.

This adds cost attribution for an existing replacement, not a new replaced
function or WK count. Product integration belongs to RT; code remains here.

[Analysis](analysis.md), [all durations](latency.csv), [medians/tails](summary.csv),
[inner/outer joins](inner.csv), [clock/accounting checks](checks.csv),
[admission](admission.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-outer-entry-cost-20261015-01/`.

```sh
python3 experiments/proto/archive/performance/outer-entry-cost/run.py --out results/NEW --stage build
python3 experiments/proto/archive/performance/outer-entry-cost/run.py --out results/NEW --stage compiled
python3 experiments/proto/archive/performance/outer-entry-cost/run.py --out results/NEW --stage native
python3 experiments/proto/archive/performance/outer-entry-cost/report.py --raw results/NEW --compiled COMPILED_ATTEMPT --native NATIVE_ATTEMPT
```
