# Full pipe/allocation selection through compiled-provider linking

Raw: `results/rt-functional-provider-class-20261019-01/`. This is the existing
46-name pipe cut and23 allocation-related roots,65 distinct names across four
configured unmodified C TUs. It is not the complete305-root allocation path or
a whole-image eBPF batch. Kernel stays bb9c7a44d; image72 and compiler0d3c5f9ab
(NULL guards64391e131) are unchanged from the preceding RT provider step.
The frozen runtime includes9afbd655f. Source hashes match the pinned kernel;
old configured Kbuild flags and the source frontend are recorded in raw receipts.
An attached setup was interrupted before a source command or guest; the resumed
setup preserves it and uses the preceding pushed3552-name frozen baseline,
not a fresh census of concurrent lane changes.

All65 names use the public `tools/rt.py source --component-closure --through run`
interface. **39 compile,12 completely admit,7 prepare,5 link.** Pipe accounts
for33 compiled/8 admitted roots; allocation-related roots compile7/admit4,
with four source names shared between lists. This is a multi-input refresh
relative to the Oct18 report,not a causal compiler delta or independent own-body
census. [Counts](functional-provider-class-20261019-01-data/baseline/source-counts.csv),
[all outcomes](functional-provider-class-20261019-01-data/baseline/outcomes.csv).

The separate native/compiled KVM guests exercise continuous ordinary BusyBox
FIFO opens,reads,writes and digest checks onCPU1. Five existing helpers settle
**5→0→5→0**,25 entry-byte checks pass,six foreground windows match native and
both background workloads drain successfully. `pipe_unlock` has1,698 compiled
calls:72 onCPU0 and1,626 onCPU1. These are bounded entry witnesses,not an
individual-function equivalence proof or a timing measurement. **New own-entry
names0; frozen union3552 unchanged.** Complete pipe and allocation units remain
unaccepted,and per-call median/tail remain unmeasured.
[Journal](functional-provider-class-20261019-01-data/baseline/live/readback.csv),
[function observations](functional-provider-class-20261019-01-data/baseline/live/functions.csv),
[FIFO checks](functional-provider-class-20261019-01-data/baseline/background.csv).

The common provider stage tries six actual imported-body joins. Five refuse
logical source types involving `pipe_lock`,despite equal physical registers
and complete argument records; one refuses an incomplete
`round_pipe_size_ul` source record. The actual shared source-type comparer
identifies a concrete metadata mismatch inside the lock graph: the native BTF
view emits unsigned-char8 with DW_ATE_unsigned,while Clang emits the same field
with DW_ATE_unsigned_char. Raw `types-diagnostic*.json.gz` preserve the original
refusal and read-only diagnostic. Neither a layout match nor source-equivalence
proof is inferred from just a type name. The next generic repair must preserve
width,signedness,field layout,annotations and calling convention,and re-run the
ordinary complete-graph verifier. The separate actual-entry context refusal
for `pipe_lock` also remains:sleepable global called in a non-sleepable program.
[Provider refusals](functional-provider-class-20261019-01-data/baseline/provider-refusals.csv),
[all refusal classes](functional-provider-class-20261019-01-data/baseline/refusal-classes.csv).

No verifier semantics/budgets,native permissions or field authority are changed.
The source products are retained for the next generic class replay. Two RT build
roots remain below3GiB; prior pushed retirement362,585,942 bytes is already
recorded by48fd3bfa0. No new files are retired before this analysis/extract is
pushed.
