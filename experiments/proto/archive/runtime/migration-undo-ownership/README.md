# Two undo calls consuming one migration journal

**Question.** After a failed migrator has returned and saved a valid counter,
can two recovery calls safely apply that undo without exclusive ownership?

**Setup.** CPU 2 claims busy, saves the counter, overwrites it and returns
injected EIO=5 with stores-done=6. Its first undo reads the valid saved value
and holds before restoring it. CPU 1 attempts another undo and normal access.
One policy only observes stores-done; another atomically reserves aborting=5;
a third waits for the first undo to return. An original-access cohort supplies
the reference. Sixteen trials per policy execute in separate native and
stock-JIT KVM guests, with atomic shared words and stock `bpf_loop` for the hold.

**Result.** Per guest, all **16 shared-undo trials** let the second recovery
restore the counter and reopen access. A normal write finishes, then the
held first undo restores its saved counter over that update. Final reads and
counter state are wrong, although both write returns, sum and call count match.
All **16 exclusive-undo controls** make the competing abort and access defer;
all **16 return-first controls** make the later abort do nothing. Both preserve
the original-access results and final state.

Native and JIT match **128 trials, 1,408 shared snapshots and 256 actor reports**.
Each guest executes 528 entries and 48 held undos. All **64 stock loads admit**:
276 BPF instructions, 1,553 JIT bytes, unchanged 1,000,000 verifier work limit.
Builds, both guests and the first extraction succeed; timeouts, unexpected
execution errors and recursion misses are zero.

**What it teaches.** The journal can hold a valid old value while two running
calls both believe they may restore it. Clearing validity after the second
undo does not revoke the value already read by the first. Recovery needs its
own ownership through restoration and reopening. This measures an ordered
same-object recovery race, not owner-death recovery or a general protocol.

[Analysis](analysis.md), [summary](summary.csv), [cases](cases.csv),
[states](stages.csv), [actor reports](reports.csv), [admission](admission.csv),
[attempts](attempts.csv) and [extended recovery lesson](../../../../../archive/lessons/migration-undo-value-validity.md).
Raw: `results/proto-migration-undo-ownership-20261011-01/`, compressed and retained.

```sh
python3 experiments/proto/archive/runtime/migration-undo-ownership/run.py --out results/NEW-RUN
python3 experiments/proto/archive/runtime/migration-undo-ownership/extract.py --run results/NEW-RUN
```
