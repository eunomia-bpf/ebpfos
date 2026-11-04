# Caller-read index preserves cursor-return admission

Passing index as a fourth scalar argument need not lose the private-step
admissions that packed progress returns lost. Moving one read across a call
can still increase verifier work while reducing state counts.

## What happened

On 2026-10-10 [5a16f1c73](https://github.com/eunomia-bpf/ebpfos/commit/5a16f1c73c22f06c22620cc8f45d184bc7732f20)
published the paired source and KVM verdicts; the [saved-run assessment](../history/data/proto-bpf-private-continuation-caller-index-20261010.md)
retains both failed forty-visit forms separately from executed smaller forms.

The [caller-index prototype](../../experiments/proto/archive/loops/bpf-private-continuation-caller-index/README.md)
pairs step-read and caller-read index at step sizes 1/4/16/40. Both carry
private pointer, captured end and previous cursor into a static step and return
only the four-byte cursor. Both retain the same 24-byte state, early completion,
state/result stores and direct call ceilings 255/64/16/7. The private volatile
index is read once per call, including zero count; only its location changes.
Sum remains read in the step after index. LLVM 18.1.3/BPF v3 ran in one stock
Linux 7.1.8 #10 KVM guest with unchanged budgets.

Both forms admit at sizes 1/4/16. Caller reads change processed work from
68,460→123,852, 62,246→62,418 and 112,768→112,769. At one visit total states
fall 2,842→2,766 and peak states 290→246 despite the work increase. Both forty
forms exhaust work at 1,000,001, with total states 32,390 and peak states 494.
These failed prefixes do not provide an eventual-work comparison. Both failures
occur inside the contextual step after a record return and command read, before
independent global recurrence validation, with no memory rejection.

LLVM and BTF retain three/four arguments, static linkage and four-byte returns.
Caller-read BPF entries grow 34→35 slots, while steps remain 37 at one visit
and shrink 57→56 at larger sizes. Entry JIT sizes grow 176→179 bytes; admitted
steps shrink 191→190 or 268→257. Frames remain entry 24 bytes and step 8/24.
Record dispatcher bytes remain identical within pairs. Register allocation and
caller value flow change, so neither a single verifier mechanism nor a read/call
cost is isolated. Four-argument steps admitting here show that argument count
alone is insufficient to explain the earlier packing failures; this does not
isolate return packing from every other difference in those experiments.

All 32,768 native and 24,576 admitted-BPF final comparisons match across counts
0–255, two recurrence cohorts, two target distributions and four command
patterns. Rejected BPF forms never execute; no timings are measured. The report
and 13 adjacent CSVs cite compressed raw at
`results/proto-bpf-private-continuation-caller-index-20261010/`.

## Root cause

The observed counters refute argument count alone as an explanation for the
earlier packed-return failures. Caller-read index supplies the same private
value through different registers/value flow, while cursor-only return keeps
successful small forms. A causal explanation of the verifier's internal
exploration is not isolated. Fewer states can accompany substantially more
processed work. [Paired counters and physical interfaces](../../experiments/proto/archive/loops/bpf-private-continuation-caller-index/README.md).

## Options and trade-offs

The following choices are inferred from the paired source. A step-side read
keeps three arguments and has less measured work at one visit. Caller-side
read keeps six successful load forms overall while shrinking step/JIT text
and enlarging the entry; its one-visit work nearly doubles. Packing index
into the result avoids a separate return-state read but loses admission in
the other controls. Moving a Linux volatile read requires preserving its
ordering, faults and concurrency observations, not just this private final
state. The stock checker sees each complete caller/callee representation;
source equivalence remains a separate P4 obligation. No timing isolates a
read or call price. Product use needs generic C++ selection, whole-image
admission evidence and representative differentials under
[Design P2/P3/P4/P9](../../docs/design.md), rather than a per-function interface edit.

## Decision and rule location

Measure caller loads, arguments and returned progress together. Snapshot matches
do not establish Linux volatile read/write history, faults, concurrency,
lock/IRQ/RCU safety, independent pointer authority, a compiler rule or WK gain.
[Design Execution and Verification](../../docs/design.md) retain those obligations.
Passing private sum as a fifth argument is a separate test of the remaining
step read and register pressure.

## Notice it early

Compare processed work as well as total/peak states, physical argument counts,
frame sizes and source read order. Use the loader's return value for successful
loads instead of incidental saved errno. Keep failed prefixes and rejected
executions separate in the [producer counters and execution extracts](../../experiments/proto/archive/loops/bpf-private-continuation-caller-index/README.md).

## Related lessons

[Carried cursor](px2-carried-cursor-reduces-work-with-larger-code.md),
[wide packed progress](px2-packed-progress-loses-small-step-admission.md),
[byte progress](px2-byte-progress-does-not-restore-admission.md).
