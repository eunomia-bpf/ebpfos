# A guard narrowed a temporary while the loop retained a broad count

A source guard can establish a small visit bound while generated code checks
one temporary and loops on another value whose range the stock verifier still
considers broad. A failed load then measures lost range correspondence rather
than the intended count threshold.

## What happened

The October 12 [scheduler-clock prototype](../../experiments/proto/archive/loops/sched-clock-verified-steps/analysis.md)
repeats the checked-operand loss in its diagnostic field reader. Clang combines
`offset < 64` and four-byte alignment into a test of `offset & ~60`.
The stock state narrows that temporary to zero while leaving the register
used in the map address unbounded. The returning program rejects after 647
processed instructions, with `math between map_value pointer and register
with unbounded min value is not allowed`. Bounding the reader's local
eight-word index explicitly repairs the private-array proof while retaining
the invalid-offset checks; it changes no Linux loop count or field selection.
The unchanged native object/controller are reused. Final 3,304 native-recorded
comparisons preserve all reads and results. [Attempts CSV](../../experiments/proto/archive/loops/sched-clock-verified-steps/attempts.csv)
and raw `results/proto-sched-clock-verified-steps-20261012-03/`, `-04/`
retain the failure and repair. This supplies no typed kernel GS authority.

The October 13 [timer JIT execution follow-up](../../experiments/proto/archive/native-abi/hrtimer-active-jit/analysis.md)
repeats this trap in a private field adapter. Its first returning load rejects
at 189 processed instructions: the guard constrains `address - base`, while
the eventual map addition uses the original address register with an unbounded
minimum. No timer BPF entry executes in that attempt. Selecting constant loads
for the six actual timer/base fields repairs only the fixture. The unchanged
cut then executes 80 comparisons and 3,136 ordered reads with zero errors;
completed native evidence is reused after checking the unchanged native
object, controller and image. Raw `results/proto-hrtimer-active-jit-20261013-01/`
and `-02/` retain both attempts. This establishes no live timer memory contract.

The same day's [standalone last-bit scan](../../experiments/proto/archive/loops/bitmap-last-verified-steps/analysis.md)
rejects its first returning load at 800 processed instructions in the private
reader. Clang checks a byte displacement but constructs the map address from
its separately shifted word index, whose range remains broad. An empty
compiler identity barrier keeps that index as the actual checked operand;
all alignment and extent checks remain. The source scan and saved-state
encoding are unchanged. The final forms execute 1,392 comparisons and 40,958
ordered word reads with zero errors, reusing unchanged separate native code.
Raw `results/proto-bitmap-last-20261013-03/` and `-04/` preserve the refusal
and repair. This is fixture proof correspondence, not a bitmap authority rule.

On 2026-10-10, [6b1baea1](https://github.com/eunomia-bpf/ebpfos/commit/6b1baea1)
published the six KVM load verdicts, separate native checks and guard states.

The [PX2 contiguous count-bound prototype](../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/README.md)
asks whether adjacent source bounds 31 through 36 admit for a branching
circular walk. Each C entry captures an unsigned count with `& 255`,
returns zero if it exceeds its bound, then performs exactly that many
visits. Each visit dispatches to one of eight shared recurrence bodies
and reads a forward/backward command. A separate unit-step counter bounds
the loop; unsigned cursor arithmetic implements circular indexing.
This is a fixture contract, not a cap proposed for Linux work.

Ordinary Clang 18.1.3/LLVM 18 BPF v3 produces six 544-byte unlinked entries,
each with 68 slots, 64 instructions and eight calls in the same order.
All 12 relocation records match. Bound 31 keeps separate upper-bound and
zero comparisons (12 conditionals). Bounds 32–36 combine the two into
an unsigned 32-bit range test: subtract `bound + 1`, then reject if the
wrapped result is below unsigned `-bound` (11 conditionals).
The 31-to-32 pair changes 11 bytes; each later adjacent pair changes only
two immediate bytes. All 14 LLVM-reported BPF frames are zero.

One one-vCPU KVM guest boots unchanged canonical Linux 7.1.8 #10. All six
loads fail with `rc=-7`, `errno=7` (E2BIG), first reporting:

```text
BPF program is too large. Processed 1000001 insn
```

The unchanged budget is 1,000,000 processed instructions. Bound 31 has
32,349 total states, 566 peak states and maximum 56 states per instruction;
bounds 32–36 each have 32,348 total, 565 peak and maximum 56. These counters
stop at the budget and do not describe completed verification cost. No
variant admitted or executed as BPF; no public loaded/JIT sizes exist.

## Root cause

The [RTC formatting prototype/CSVs](../../experiments/proto/archive/loops/rtc-format-verified-steps/analysis.md)
repeats this in byte and zero-initialization accessors. `-03/` guards the
relative displacement but adds an unbounded original address to the map;
`-04/` moves byte accesses into private helpers, whose own checks disappear
through caller specialization. Both loads retain a named step success but
execute zero compiled cases. External byte accessors keep independent bounds
in `-05/`; its direct zero initializer still has the same displacement/address
loss. Final `-06/` uses checked byte accessors for that fixed 24-byte operation
too and compares all 1,944 cases, including every pending prefix. All source
loops, source initializations and access checks remain. This repairs fixture
range correspondence, not live kernel buffer authority. Raw
`results/proto-rtc-format-20261014-03/` through `-06/` retains each refusal.

The saved bytecode and verifier states show why the source range does not
become the loop range. It loads the raw field into `r7`, copies its low
32 bits to `w1`, and masks that copy to 255. At bound 31, the guard narrows
`w1` to at most 31 and excludes zero. Yet the loop uses `r7`, masked
separately after the guard. At slot 12 the verifier prints `R7` with
maximum 255; the first backedge also retains that maximum. Later it
explores `R8=32` with `R7` ranging 33–255. Bounds 32–36 similarly retain
maximum 255 for `r7` and show a counter beyond their source bound.
These are abstract verification states, not execution of out-of-contract
visits. The evidence shows missing range correspondence between the
checked temporary and the loop operand; it does not establish a complete
account of state pruning or a verifier soundness defect.

The [preceding mask experiment](../../experiments/proto/archive/loops/bpf-loop-branch-count-range/README.md)
admitted its 0–31 variant at 976,418 processed instructions. Its count
mask directly establishes the range of the loop operand. That result
cannot be transferred to a guarded 31-visit source merely because the
valid-input work agrees. Generated guard/control-flow structure differs;
the two entries also define different out-of-range behavior. This new
run does not find an admission threshold at 31–36: the intended range
did not survive on the loop register. A separate narrow/wide count
control should inspect the final guard and loop operands before attempting
any threshold inference. No product lowering or WK gain follows.

All 3,312 separate native checks match a single-step recurrence oracle,
including 96 empty cases. Every valid count per variant is tested with
four command patterns, two recurrence counts and two dominant targets.
Actual inputs, permutation and command bytes are retained. Snapshots
check result, final observed and unchanged inputs/count/commands; they
do not prove every volatile store, fault or concurrent mutation. Native
entries are each 289 bytes; no timing or out-of-range execution is measured.

The README analyzes raw `results/proto-bpf-loop-contiguous-count-bound-20261010/`,
retaining 80 gzip files (4,488,941 bytes), including complete rejection logs,
seven executed source snapshots, KVM output and generated work archive.
The adjacent 19 CSVs total 383,935 bytes.
[admission.csv](../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/admission.csv)
preserves verdicts, stopped counters and rejection tails;
[guard-ranges.csv](../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/guard-ranges.csv)
preserves the actual guard, mask and loop state lines;
[bound-bytes.csv](../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/bound-bytes.csv)
records the byte comparison. The separate post-run inspection script has
its own matching raw snapshot and supplies no execution claim.

## Options and trade-offs

The October 12 [allocator-hint prototype](../../experiments/proto/archive/loops/percpu-hint-verified-steps/analysis.md)
reproduces missing range correspondence at a diagnostic store rather than
a loop. In the third attempt, the cut function and reader verify independently,
but the writer checks `address - base - 20` in R4 and adds
`address - base` in R1 to the map pointer. The checked register is bounded
to 0–31; the actual addition retains an unbounded minimum. The object rejects
after 56,957 processed instructions with
`math between map_value pointer and register with unbounded min value is not allowed`.
Raw `results/proto-percpu-hint-verified-steps-20261012-03/compiled/1-verifier.log.gz`
retains both operands. The next diagnostic recipe keeps the displacement
separate with an empty compiler identity barrier before its guard and uses
that checked displacement for the store. All checks remain visible to the
verifier; no bytecode is patched, budget changed or source scan capped.
This changes the private observation adapter, not a product memory contract.

- Retain this compiler output. It preserves the checked native fixture outputs
  at little implementation effort but all six closures reject under the stock
  budget. The source guard alone cannot supply the missing emitted proof fact.
- Preserve correspondence between the checked count and the actual loop
  operand. This is a possible generic compiler direction, requiring width,
  value-flow, ordering and full-closure tests. A narrow/wide control is proposed
  in [the analysis](../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/README.md),
  not an implemented repair or measured performance improvement.
- Replace the guard with a smaller mask. The earlier fixture admitted mask 31,
  but masking changes out-of-range behavior and valid work. It cannot be
  substituted for Linux's guard without a source-equivalence argument.
- Add arbitrary caps, runtime fallback or a larger verifier budget. These
  avoid the required proof and conflict with [P3/P4](../../docs/design.md) and
  [AGENTS.md](../../AGENTS.md). No such fix was used.

## Decision and rule location

The [prototype analysis](../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/README.md)
and its [guard-state CSV](../../experiments/proto/archive/loops/bpf-loop-contiguous-count-bound/guard-ranges.csv)
own the observed loss of correspondence. [Design P3/P4/P6](../../docs/design.md) owns
faithful compiler proof shapes with unchanged stock checking. No count threshold,
product lowering, BPF execution, timing or WK gain follows from this run.

## Notice it early

Inspect the final guard register and loop register, including their widths and
the mask's placement, before loading variants to infer a threshold. Distinguish
abstract states beyond the source bound from actual executed visits. Compare
the first backedge facts with the source contract and keep rejected counters
budget-stopped.

## Related lessons

[Count-mask work budgets](px2-branch-walk-count-range-budget.md),
[changing direction and proof work](px2-changing-direction-hits-verifier-budget.md),
[loop scalar range](loop-scalar-range.md),
[source-width index flow](truncated-index-check-copy.md).

## UTF16 output-writer recurrence, 2026-10-13

The [UTF16 conversion prototype](../../experiments/proto/archive/loops/utf16-conversion-verified-steps/analysis.md)
repeats the checked-operand loss in its private byte writer. Attempt `-02/`
rejects after 751 processed instructions: the guard narrows the offset relative
to the output start while the map addition uses an offset relative to the input
base, whose minimum remains unbounded. Rewriting the relative expression in
`-03/` preserves the same refusal after Clang arithmetic folding. Outlining
the byte store behind its relative-index argument makes the checked scalar the
actual store index, with all original extent/width checks retained. After the
separate function-info repair, `-05/` admits the unchanged four-cut source forms
and matches 3,952 separate-native KVM comparisons, 255,416 reads and 122,008 byte
writes. Raw `results/proto-utf16-conversion-20261013-02/` through `-05/` and the
[attempts CSV](../../experiments/proto/archive/loops/utf16-conversion-verified-steps/attempts.csv)
retain both writer refusals and the final result. This changes only private
fixture proof correspondence, not Linux conversion, saved-state encoding or
live buffer authority.
