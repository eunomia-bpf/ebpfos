# Group width changed repeated caller text and verifier state counts

Reducing a shared loop group's width also reduces the inline remainder in
every caller. Repeated text savings can therefore grow with reuse while
verifier states move independently, and comparisons against a wider inline
baseline do not isolate the benefit of sharing.

## What happened

The 2026-10-10 [7ffdb3a0](https://github.com/eunomia-bpf/ebpfos/commit/7ffdb3a0)'s [prototype and analysis](../../experiments/proto/archive/loops/loop-group-width-reuse/README.md),
[program results](../../experiments/proto/archive/loops/loop-group-width-reuse/results.csv),
[comparisons](../../experiments/proto/archive/loops/loop-group-width-reuse/comparisons.csv),
[checked outputs](../../experiments/proto/archive/loops/loop-group-width-reuse/checks.csv) and
[function sizes](../../experiments/proto/archive/loops/loop-group-width-reuse/functions.csv)
record one-vCPU/4-GiB KVM on unchanged stock Linux 7.1.8 #10. Clang/LLVM
18.1.3 O2 compiled matching C for native x86/BPF v3. Raw:
`results/proto-loop-group-width-reuse-20261010/`.

Twelve programs vary 1/2/4/8 distinct bound-127 recurrences and three body
placements: inline sixteen-step groups, shared eight-step body, or shared
sixteen-step body. Remainders stay inline; every update writes a volatile
field. Distinct seed XORs/result additions remain inside each recurrence.
All twelve loaded on stock verification. All 96 BPF/native batch sums and
final fields matched the independent oracle; inputs stayed unchanged.

Eight-step sharing uses 595/904/1,507/2,741 JIT bytes across the four caller
counts; sixteen-step uses 941/1,436/2,411/4,389. Savings are
346/532/904/1,648 bytes, reaching 37.5% at eight callers. Entry bytes match.
Each eight-step recurrence is 289 bytes against 475, and its helper is
195 against 355. The measured formula is `186*N + 160`: shorter inline
tails save 186 bytes per caller and the helper saves 160 once. Actual
loaded metadata retains all distinct callers and one helper per shared
program, excluding unused ELF definitions.

Smaller text still explored more states. At eight callers, eight-step
reports 36,941 processed instructions and 2,413 total states, against
37,007 and 2,407 for sixteen-step. Peak stays 232. Across 1/2/4/8 callers,
total-state differences are +1/0/+2/+6 despite fewer processed instructions
in every pair. The instruction limit stays 1,000,000. Entry dispatch also
changes across caller counts; these toy counts give no WK admission credit.

## Root cause

Eight-step grouping removes eight static updates from both the shared body
and every inline remainder. Actual JIT retains seven/eight store sites per
eight-step recurrence/helper and fifteen/sixteen for sixteen-step. The
smaller remainder is repeated across callers, so width savings grow with
caller count. Text length does not determine the verifier's explored states;
no isolated explanation of individual state differences was measured.
Inference: considering only the helper's 160-byte reduction would miss the
186-byte reduction repeated in each caller; treating smaller text as fewer
states would also misstate these actual stock results. [Measured pairs](../../experiments/proto/archive/loops/loop-group-width-reuse/comparisons.csv).

Against sixteen-step inline code, eight-step sharing saves `500*N - 195`
bytes and is smaller at the first tested caller. That comparison changes
width and sharing together. It cannot establish eight-step sharing's
break-even against an eight-step inline baseline, which was not built.
Sixteen-step sharing has its own matched-width threshold at two tested
callers. Coefficients and thresholds belong to these bodies/compiler.
The later [same-width control](px2-eight-step-sharing-break-even.md) supplies
that missing baseline and finds a 41-byte increase at one caller. It does not
retroactively make the earlier mixed-width comparison sharing-only evidence.

All 65 ELF functions emit zero BPF stack sizes, while machine frames and
helper calls remain. No cycles were measured. Earlier timing controls
cannot price this guest. Aggregate checked values do not prove every input,
dynamic volatile update, fault or concurrent observation.

## Options and trade-offs

Inlining repeats a body and avoids its call boundary. Sharing repeats only
the tails but adds helper text and execution calls. Smaller groups reduce
both body and tail text and increase loop calls. To separate width from
sharing, compare inline/shared forms at the same width before measuring
reuse across callers. Inspect complete loaded closures, proof work and
timing separately. These choices fit [Design P2–P4/P6/P9](../design.md),
with compiler-placement effort and no general width policy selected.
[AGENTS.md](../../AGENTS.md) owns unchanged verification and real evidence.
No product rule, Linux-function speed or cross-entry text sharing follows.

Faithful Linux lowering also needs dynamic store, fault and ordering effects,
not only the aggregate oracle used here. A compiler can select inline or
shared groups after matching those effects, at additional placement-analysis
effort. All tested choices use unchanged stock admission; altering proof
budgets to favor a width is excluded. Runtime call/loop costs remain unpriced
in this experiment. [Prototype scope](../../experiments/proto/archive/loops/loop-group-width-reuse/README.md).

## Decision and rule location

Separate width from sharing and inspect the complete loaded call tree under
[design Compilation/P2–P4/P6/P9](../design.md). The analysis leaves general
placement open; [AGENTS.md](../../AGENTS.md) requires real stock/execution
evidence before a performance or admission claim.

## Notice it early

Count repeated remainder text as well as helper text. Include matched-width
inline/shared controls, and preserve each pair's processed work and explored
states when smaller objects have more states. Distinguish zero ELF stack
sizes from actual machine frames. [Function sizes](../../experiments/proto/archive/loops/loop-group-width-reuse/functions.csv),
[stock results](../../experiments/proto/archive/loops/loop-group-width-reuse/results.csv).

## Related lessons

[Equal-width sharing threshold](px2-eight-step-sharing-break-even.md),
[Single-caller group width](px2-loop-shared-group-width.md),
[reuse among callers](px2-loop-shared-body-reuse.md),
[entry/helper copies](px2-entry-helper-text-sharing.md),
[performance attribution](performance-attribution.md),
[store events versus final values](store-event-versus-final-value.md).
