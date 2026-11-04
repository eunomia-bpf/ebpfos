# A scheduler subset that loads for native callers

Question: can RT's checked scheduler object load in the non-sleepable context
needed by its native callers, and what unchanged subset loads immediately?

Setup: use RT's original image and library. Load normally as
`BPF_PROG_TYPE_TRACING` / `BPF_TRACE_REPLACE`, with component metadata and
sleepability disabled. Keep every verifier check and the 1,000,000 limit.
C++ selects complete source functions; it changes only the unexecuted
diagnostic root and removes omitted definitions with LLVM's normal dead-code
pass. No retained source body, prototype, check or loop changes.

| Scope | Result | Originals independently checked | Instructions processed |
|---|---:|---:|---:|
| Complete 135 |−ENOENT|0|0|
| Original scalar 63 |0|63|2,087|
| Expanded 88 |0|88|5,054|

The complete object stops at the existing `ud2_terminal` instruction entry,
BTF ID 32777: it is unavailable in this load context. The expanded selection
excludes whole call closures containing instruction primitives. All 88
retained source bytecode extents are **identical** to RT's complete object.
The final 135/88 comparison uses the same original RT image in separate KVM
guests. The earlier 63 control uses the cost fixture's image with identical
native BTF and verifier code.

What it teaches: the earlier sleepable load does not establish native-call
admission. RT now has an 88-body fallback with the original typed Linux globals
and source write permissions. Its existing cold ABI check accepts 85; four
of those live only in discarded init text, leaving **81 live ABI candidates**.
Seven of RT's currently discovered immutable function-pointer cells target
this subset. None is published by this prototype.

**Active real entries: 0.** No diagnostic root executes and no new timing or
BusyBox differential is claimed. RT owns publication and rollback; P owns any
L1 instruction-registration repair needed for the complete set.

[Analysis and exact handoff](analysis.md), [KVM verdicts](admission.csv),
[all selections](context-selection.csv), [unchanged bodies](context-code.csv),
[publication candidates](publication.csv).
Raw: `results/proto-sched-native-context-subset-20261015-01/`.

```sh
python3 archive/experiments/proto/archive/native-abi/sched-native-context-subset/build.py --out results/NEW
python3 archive/experiments/proto/archive/native-abi/sched-native-context-subset/context.py --out results/NEW
python3 archive/experiments/proto/archive/native-abi/sched-native-context-subset/context.py --out results/NEW --object results/NEW/work/context-subset.o
```

These commands borrow RT's retained preparation. Restore those inputs first
after its build retires. `report.py` accepts actual `--full` and `--subset`
attempt labels; defaults identify this run's final guests.
