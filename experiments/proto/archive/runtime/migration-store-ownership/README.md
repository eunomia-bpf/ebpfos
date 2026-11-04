# Migration store ownership and recovery before return

**Question.** Can undo safely reopen original-layout access after the migrator
releases ownership of all object stores, before that invocation returns?

**Setup.** CPU 2 claims busy, saves a valid old counter and reserves writing=4.
It holds before its field store. CPU 1 attempts abort and normal access; all
defer while writing is owned. Release lets the migrator overwrite the counter
and publish stores-done=6. It then holds again, with no further state or journal
writes on its return path. One policy undoes and completes normal access during
this second hold; a control waits for actual invocation return. An unchanged
cohort supplies the reference. Sixteen trials per policy execute in separate
native and stock-JIT KVM guests, with atomic shared words and stock `bpf_loop`
for the two diagnostic holds.

**Result.** Per guest, all **32 abort attempts while writing is owned defer**,
and their reads and writes also defer. All **16 undos after stores-done** restore
the counter and complete the next normal write while the original invocation
remains held. Releasing its return path preserves that update. All **16
return-first controls** also match unchanged returns and final state.

Native and JIT match **96 trials, 1,152 shared snapshots and 192 actor reports**.
Each guest executes 448 entries, including 96 applied writes and 64 hold stages
in 32 prefixes. All **48 stock loads admit**: 308 BPF instructions, 1,685 JIT
bytes, unchanged 1,000,000 verifier work limit. Guest timeouts, unexpected
execution errors and recursion misses are zero. One host extraction error in
inherited map-count constants was corrected; its failed log is retained.

**What it teaches.** Recovery can finish before invocation return when the
source establishes that no object writes remain and retains exclusion until
undo finishes. A passing cancellation comparison alone did not establish that
boundary in the previous prototype. Ending object writes does not make the
still-running code safe to retire. This fixture measures one ordered recovery
protocol, not general migration, owner-death recovery or a latency bound.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv) and [extended recovery lesson](../../../../../archive/lessons/migration-undo-value-validity.md).
Raw: `results/proto-migration-store-ownership-20261011-01/`, compressed and retained.

```sh
python3 experiments/proto/archive/runtime/migration-store-ownership/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-store-ownership/extract.py --run results/NEW-RUN
```
