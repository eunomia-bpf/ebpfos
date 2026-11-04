# Keep Linux's CPU cleanup test on the checked pointer

**Scheduler235/827 linked (+1);277 bindings together.** Core91/331,
fair25/87, rt5/42, deadline17/76. New: `wake_up_if_idle`.
[All23 file counts](files.csv), [all827 functions](functions.csv).
No file is complete. Raw: `results/sch-cpu-nulls-20261016-01/`.

Linux's scoped-lock destructor tests whether its runqueue pointer is NULL
before unlocking. The retained LLVM unit already uses the checked original
CPU producer for its memory and lock operations, but still computes the
cleanup test as `offset[cpu] == -ptrtoint(template)`. The verifier rejects the
remaining unbounded CPU-offset arithmetic before checking the rest of the body.

The generic C++ storage pass now reuses the same checked producer for that
NULL equality/inequality. It rechecks the original persistent offset allocation,
physical/debug layouts and immutability after initialization, including an
already bound unit. The matching CPU area must select one exact nominal object
base, not padding, an interior address or overlapping storage. The checked call
witness and actual BTF prototype must identify that object's generated native
CPU producer, with the same source CPU operand and a dominating call. An existing checked non-NULL
branch must dominate the comparison too; optimization-only attributes do not
qualify. This excludes within-array CPUs that the producer rejects. The
existing producer result remains nullable. The original branch and cleanup
edges remain; only the replaced operands' dead ordinary chains are removed.
Other uses, volatile/atomic loads, unknown producers, different CPUs and
non-dominating calls retain their source expressions. [Soundness and limits](../../../docs/idioms/memory-model.md#retained-cpu-instance-null-comparisons-october16).
No pointer, trust, lifetime, write authority or index fact is fabricated.

Code review strengthened initial eligibility to require the existing non-NULL
edge: a CPU can fit the physical array while being rejected by the checked
producer. Three new negative controls cover missing/reversed edges and
attribute-only promises. Rebuilt final object/table pairs are byte-identical
to both KVM offers, so their exact load/link receipts are reused; no second
execution is claimed for this eligibility restriction.

All16 retained CPU-root originals receive fresh normal preparation, in source
file order. Eight emit; the other8 retain their earlier compiler/entry/closure
failures. Only `wake_up_if_idle` changes: its complete relocatable BPF symbol
shrinks608→504 bytes,76→63 BPF slots, with15 call instructions in each.
Its field declarations are byte-identical. All other7 emitted objects and
all8 field tables remain byte-identical. [Object comparisons](object-comparisons.csv),
[complete-symbol code counts](code.csv), [every arrival](arrivals.csv).
The initial symbol-filtered disassembly stopped at local labels; full symbol
extents supply the reported counts. No loaded-JIT or timing inference follows.

Thirty-four LLVM controls retain producer identity, CPU identity, dominance,
NULL predicate, ordinary independent uses and volatile/atomic operations.
Four actual-input controls check the valid case and refusal with a missing
offset description, mismatching array shape or wrong root extent.
All8,192 host return/producer-call/cleanup comparisons match, with one producer
call in every case. Another4,608 unguarded pairs vary the producer’s valid CPU
count independently of its array extent; the final rule refuses that rewrite
and preserves every source result/effect. Existing CPU-storage controls pass on9 source functions:
6 selections, wide/unproved/volatile/mutable and ordinary-pointer refusals,
original volatile accesses and idempotence. [Controls](controls.csv),
[storage gates](gate-controls.csv), [counts](controls-summary.csv).
An initial C++ fixture declaration mixed inferred pointer types; splitting it
repairs the build. The storage suite first used system pahole1.25, then lacked
the copied1.31 shared-library path. The corrected frozen1.31 recipe passes;
all failed/corrected commands remain. [Diagnostics](diagnostics.csv).

Two owned four-CPU/2GB KVM boots offer the exact preceding276 bindings plus the
two core candidates. Both admit, link in place and restore277; `update_rq_clock`
retains its different live CPU-address/offset-PHI expression and verifier refusal.
Zero cold-link/controller errors; positive workload passes and forced workload
failure restores the full set. All4174 entry-byte observations match.
[Arms](arms.csv), [entry bytes](entry-bytes.csv). The other14 class members are
host-preparation scope, not newly offered guest functions. Previous raw verdicts
remain in `results/sch-cpu-roots-20261016-01/`.

Execution retains the same Linux7.1.8 build6 image, LLVM18.1.3/BPFv4 and
historical2048 subprogram cap; this is not pristine stock256. The separate
native oracle remains
`results/sch-native-link-20261016-01/baseline-kvm/native/`.
No kernel, verifier, budget, registration, native API, whole-image batch or
timing study. Individual hits, Linux return/state equivalence and per-call
cost remain unmeasured. Compilation columns reuse WK's807/827 census; this
step does not claim a fresh complete compilation.

U/V: the exact cleanup comparison is repaired; `update_rq_clock` retains a
merged immutable offset and scalar CPU allocation, rather than this equality.
P/SC/RT: other packet ABI, missing compiled callee and target-set obligations
remain listed in the preceding [class report](../../../../experiments/sch-file-link/cpu-root-constants-20261016/analysis.md).
This result grants no authority to bypass them.

The277-function `current-functions.json.gz` handoff preserves all276 preceding
artifact triples and adds one stable triple. Exact compiler/tools, inputs and
frozen runtime/orchestration archives pass readback. SDK binaries retain the
preceding SCH compiler archives as their source reference. [Archives](archives.csv).
After feature commit `904018ae5` was pushed, all three archives passed a
second full readback and the owned build tree was removed. All831 stable
artifact paths remain for277 functions; zero SCH build trees remain. Borrowed
and raw evidence remain. [Retirement](retirement.csv).
