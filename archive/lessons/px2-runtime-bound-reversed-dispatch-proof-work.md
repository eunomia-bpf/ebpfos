# A runtime bound reversed a dispatch hint's verifier-work saving

Equal emitted code widths do not predict verifier exploration. A bounded input can change scalar/path relations enough to reverse a dispatch hint's proof-work advantage, without changing verifier budgets. [Recorded source shapes](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

## What happened

On 2026-10-10 [bbe58314](https://github.com/eunomia-bpf/ebpfos/commit/bbe58314dc9162de2810e02a861968226a8b7d5c) publishes the following one-vCPU/4-GiB KVM control. Source/runtime inputs and separately compiled predecessor are identified in its [analysis and adjacent extracts](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

The [PX2 batch-length prototype](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md)
used the same six loaded BPF programs at 64, 128 and 256 records per entry.
An added scalar gave the loop bound `(records_minus_one & 255) + 1`;
ordinary LLVM 18 lowered it to a countdown. Clang 18.1.3/BPF v3 and the
unchanged canonical Linux 7.1.8 stock verifier/JIT ran in one KVM guest.
All six programs admitted within the unchanged 1,000,000 instruction budget.
7,272 timed BPF batches and 1,212 separately run untimed native C batches
matched a single-step oracle on sums, final observed field and unchanged
input/length fields. No native cycles or Linux functions were measured.

The entry dispatched over eight targets with an original tree, an unhinted
Boolean target-0 guard, or a probability-0.890625 hinted guard. Bodies were
inline/shared eight-step recurrences with volatile writes, masked counts
0–127; measured counts were 0 or 112. Only hints retained optimized switch
weights. Tree and guard unlinked entry bytes and ten relocations matched.
Hinted entries changed branch/call ordering and relocations while preserving
all entry sizes: 47 ELF slots, 45 instructions, nine conditional branches,
eight direct calls and 242 JIT bytes. Inline complete programs all had
639 slots/3,786 JIT bytes; shared all had 483 slots/2,749 bytes.

The [preceding constant-bound control](../../experiments/proto/archive/dispatch/bpf-dispatch-warmup/admission.csv)
had 636/480 slots and a 256-record entry bound. It processed
39,602/36,941 instructions for inline/shared tree or guard, versus
31,111/28,450 for hints: an 8,491-instruction saving in each style.
The new [runtime-bound admissions](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/admission.csv)
reversed this relation:

| Style | Tree/guard processed | Hint processed | Hint minus guard | Tree/guard states | Hint states | Tree/guard peak | Hint peak |
|---|---:|---:|---:|---:|---:|---:|---:|
| Inline | 35,511 | 52,084 | +16,573 | 2,197 | 2,247 | 156 | 242 |
| Shared | 32,850 | 49,423 | +16,573 | 2,201 | 2,250 | 157 | 242 |

## Root cause

Maximum states per instruction were 26 tree/guard versus 31 hint. The new
entry added only three ELF slots to express the bounded input, yet its
proof-work response to dispatch ordering differed. Equal JIT widths did
not predict equal verifier work. This compares separately compiled source
shapes under the same recorded compiler/kernel; it does not identify the
exact pruning cause. Full raw logs and disassembly remain available. Profile
weights describe frequency, not reachable-target authority; all eight
functions remain in each loaded closure. Changing the runtime input needs
no new proof after loading the bounded program.

## Options and trade-offs

Keeping a constant bound preserves that source shape, but replacing a requested length with unconditional full work changes valid behavior. A bounded runtime loop preserves requested work and proves the entire 1–256 domain once; it can cost different proof exploration even at equal widths. A constant outer bound with a source-faithful early exit is another compiler shape requiring its own proof/measurement, untested in this control. Hints may change ordering but cannot remove reachable targets or justify larger budgets. The exact pruning cause is unisolated; runtime performance and proof counts must be evaluated separately. [Design P3/P4/P6/P9](../../docs/design.md), [two shape verdicts and limits](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

The same run's [different-length baseline lesson](per-record-baseline-length-comparisons.md) separately records why lower absolute per-record costs did not establish changed relative hint benefit. No Linux-function speed, whole-image admission gain or invariant-cost proof follows.

## Decision and rule location

Evidence: the prototype's 19 adjacent CSVs total 576,017 bytes. Seven
executed sources, complete KVM serial/archive, verifier/code output and
separately saved post-run inspection remain compressed under
`results/proto-bpf-dispatch-batch-size-20261010/`. This records a source-shape
and measurement fact, adding no product rule. Current requirements remain
in [CONTRIBUTING.md](../../CONTRIBUTING.md) and [design P3/P4/P6/P9](../../docs/design.md).

## Notice it early

Compare complete stock processed/state/peak counters for each actual bounded source shape, not just instruction/JIT sizes. Keep requested runtime values inside the admitted domain and preserve all targets. These are the recorded distinctions; a causal pruning explanation or a compiler policy still requires further evidence. [Full verifier/code extracts](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

## Related lessons

[Boolean dispatch proof work](px2-bpf-boolean-dispatch-proof-work.md),
[absolute versus relative warmup cost](px2-dispatch-warmup-absolute-versus-relative.md),
[performance attribution](performance-attribution.md).
