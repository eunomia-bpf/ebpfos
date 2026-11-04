# Scheduler priority-list selection across verified steps

**Question.** Can the unchanged generic loop cut admit
`pick_next_pushable_task` while preserving priority-list order, skipped running
tasks and final task validation? Completed WK `140427Z` records an infinite
loop on **841 overlapping BusyBox paths**. This function had no prior measured
prototype; those counts do not predict additive admission gains.

**Setup.** Extract one original function from canonical LLVM 18.1.3 IR.
Split its single back edge with the existing C++ transformation; no carried
state encoding change. Compare unsplit, one-step and sixteen-step forms.
Separate native/BPF four-vCPU KVM guests use the existing Linux 7.1.8 #63
GCC-built diagnostic image, with unchanged stock verifier/JIT limits.
The native original retains its trap instructions; observed forms keep all
five validation branches and record terminal failures. Equality is measured
for valid nontrapping calls on private objects.

**Result.** Unsplit rejects as an infinite loop after 132 processed
instructions. Step/group admit independently at **318/360**, limit
**1,000,000**. **768 comparisons** against 384 separate-native calls preserve
**25,656 ordered reads**, input bytes, pending prefixes and completed results;
zero errors/traps. Lists range from empty to 127 tasks, with eight running
patterns, two CPU values and three physical orderings. Invalid final-check
fields on skipped tasks confirm that validation stays after selection.
Original WK admission gain remains **zero**.

**What it teaches.** Cut after a nonzero `on_cpu` read and its predecessor
PHI stores. Save the runqueue, sentinel, skipped node and phase; resume at the
header by reading the skipped node's next link. Do not repeat the initial
emptiness read or validate tasks that were skipped. The existing generic
record is 112 bytes/eight saved cells, measured without refining it. Source
completion has no imposed retry cap. Live typed objects, synchronization,
compiled re-entry and original terminal instruction semantics remain open.

[Analysis](analysis.md), [measurements](measurements.csv),
[exact edge](boundaries.csv), [native edge counts](native-edges.csv),
[cases](cases.csv), [attempts](attempts.csv), [WK selection](priority.csv).
Raw is compressed under `results/proto-rt-pushable-20261013-{01,02,03}/`;
`-03/` is complete. First relocation failure and interrupted superseded
setup remain distinct. All prototype code stays here; no product/kernel
edit, canonical copy, new machine operation or whole-image batch.

```sh
python3 experiments/proto/archive/loops/rt-pushable-verified-steps/run.py --out results/<fresh-run> --source results/proto-rt-pushable-20261013-preflight/leaf.bc.gz
python3 experiments/proto/archive/loops/rt-pushable-verified-steps/extract.py --raw results/<fresh-run>
```

Omit `--source` to extract only this function using the available WK linker
(`--linker` can select its path). `shape.cpp source` checks original layouts
before stripping debug data. Python builds, launches KVM and extracts data;
LLVM transformations and the libbpf controller are C++.

The requested scheduler/timekeeping/allocator/list-tree results are joined in
the existing [core handoff](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/handoff.md).
RT's completed [8/32/128-entry measurement](../../runtime/entry-drain-scaling/README.md)
reports close/idle scan/reopen totals of **510/1,740/6,620 ns**, with 13,635
matching observations. Waiting for actual callers, contention, rebinding and
retirement are excluded; this already measured question is not rerun.
