# Cost of a checked word inside a scheduler record

## Question

What does the new record-field word-index check cost on a real typed kernel
object, compared with the same load whose zero index is a checked caller
contract? The [preceding admission prototype](../../../../../archive/experiments/proto/archive/typed-memory/sched-record-word-checks/README.md)
left this price unmeasured.

## Setup

The C++ fixture isolates the actual volatile, alignment-one, 64-bit CPU-mask
load from frozen `find_lock_lowest_rq` unit4014: task argument, offset808,
logical word index. Preserve the source load and adjacent compiler barrier.
The existing generic pass inserts `if (index != 0) return -ERANGE` at the
access, then uses a constant-zero word address. No saved state or resume entry.
The reference uses `arg:max:0`; the checker enforces that contract at callers.
Both use the same trusted task-pointer contract and the real
`bpf_get_current_task_btf` producer. No private object or invented pointer.

KVM, LLVM18.1.3/BPFv4, compiler `fab7fa73a` headers and the same image as the
827-function comparison. Pin CPU0; verify TSC before/after and disable BPF
statistics. Three loaded copies, 63 rotated paired rounds, 128/1024 calls per
window. An independently loaded twin reference has identical worker machine
code. Check the actual task mask against native `sched_getaffinity`; check
three invalid indices and two refused caller contracts separately from timing.

## Result

**653,184 timed fragment calls in 1,134 windows; 36 successful ordinary
program loads and six refused callers.** All18 result controls match.
Checked-minus-reference paired medians span **−0.303 to +0.625ns/call**.
The identical-code control spans −0.303 to +0.313ns/call. Against the twin,
checked medians span −0.303 to +0.313ns/call. These are window averages,
including loop/call/timer cost; p95/p99 are retained, not single-call tails.
This experiment does not establish one fixed branch price.

The worker changes **25→27 BPF slots, 136→126 JIT bytes, 32→35 static x86
instructions**. Its valid path replaces two variable-address instructions
with a check and constant address. It still performs eight byte loads and
fourteen combining instructions; neither worker has calls or spill stores.
Both timer callers have the same32 BPF slots. [Exact loaded instructions](native-instructions.csv),
[BPF instructions](bpf-instructions.csv), [code counts](code.csv).

The scheduler census stays **286/827 admitted versus150** in the matched
reference:136 additional known admitted bodies,337 rejected,155 unexamined,
49 uncompiled. This cost step adds zero admissions or real entries.
[Counts](counts.csv), [prior check cost scopes](prior-check-costs.csv),
[window summaries](summary.csv), [paired differences](paired.csv),
[loads](loads.csv), [controls](checks.csv), [short analysis and handoff](analysis.md).

## What it teaches

A bounds check also changes address generation; instruction counts and one
loaded copy cannot isolate a nanosecond price. Here, placement variation is
comparable with the measured difference. The largest remaining instruction
sequence is the original alignment-one read. Recovering valid alignment is
an independent compiler proof obligation; this prototype preserves it.
Checks still cannot create pointer origins, lifetime or write permission.

No compiler product, kernel, verifier, JIT or limit change. The frozen image
has the two approved generic type rules and its historical2048-function cap;
these programs contain only two functions. This measures a source fragment,
not a complete scheduler function, Linux workload, native body or activation.

Raw evidence: `results/proto-sched-record-word-cost-20261016-01/`.

```sh
python3 experiments/proto/archive/performance/sched-record-word-cost/run.py --out results/<fresh> --stage build
python3 experiments/proto/archive/performance/sched-record-word-cost/run.py --out results/<fresh> --stage kvm
python3 experiments/proto/archive/performance/sched-record-word-cost/report.py --raw results/<fresh>
```


After analysis and CSV push `34a8b745c`, the completed raw tree was retired
(1,170 files; 88,043,520 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
