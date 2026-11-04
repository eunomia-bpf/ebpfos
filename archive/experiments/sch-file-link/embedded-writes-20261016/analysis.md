# Keep helper writes in the containing object's coordinates

**Scheduler234/827 linked (+2);276 bindings together.** Core90/331,
fair25/87, rt5/42, deadline17/76; cputime10/12. New entries:
`entity_eligible` and `task_cputime_adjusted`. [Every file](files.csv),
[all827 functions](functions.csv). No file is complete.
Raw: `results/sch-joins-20261016-01/`.

SC's committed packet/convention rule resolves all four recorded fair joins.
Fresh normal preparation emits three; `pick_next_entity` reaches the runtime's
unsupported pointer-result entry contract. `entity_eligible` verifies and links.
The other two emitted callers retain actual storage/writability refusals.
[Arrivals](arrivals.csv). No native return is reinterpreted to bypass that limit.

U's current field tool alone preserves the cputime refusal: the helper writes
`prev_cputime.utime/stime`, but its caller supplies `task_struct.prev_cputime`.
The verifier retains the task object and checks task offsets1344/1352; the
helper's existing relative offsets0/8 do not describe them. The generic C++
analysis now translates each actual helper store through a direct call's exact
constant embedded-member argument. It proves the complete nominal BTF member,
then reuses ordinary field/span checks in the containing coordinates. This
adds exactly two helper declarations; no caller's unrelated fields transfer.
Unions, overlaps, bitfields, partial/unknown addresses and equal-sized nominal
alternatives supply no containing declaration. These are load-time destination
rows only: no pointer, stored-value, trust, lifetime, writability or read fact
is promoted. Ordinary writer tables remain unchanged.

Both preparations emit4/5. All four resulting object files are byte-identical
before/after this write-analysis fix; no instructions or per-call work are
added. [Object comparisons](object-comparisons.csv). Initial positive/failure
KVM arms link275, with cputime still refusing its actual parent-coordinate
store. Final arms link276 after the two declarations are derived.
[Initial arms](diagnostic-arms.csv), [final arms](arms.csv). No field table is
patched manually and no kernel/verifier/budget/export change is made.

Seventeen full source/call-site controls,18 BTF-shape controls and44 existing
field controls in each tool pass. Twenty-four provider packet controls pass,
with1,285 host return/store pairs. Source inputs and ordinary writer tables
remain unchanged. [Counts](control-counts.csv), [cases](controls.csv),
[BTF shapes](object-controls.csv). Initial archive-selection, copied executable
mode and invalid fixture-construction assumptions caused setup failures; the
corrected controls above pass and the recorded diagnostics remain. [Diagnostics](diagnostics.csv).

Both final owned four-CPU/2GB KVM boots preserve every274 preceding binding and
admit/link/restore276, with zero cold-link/controller errors. Positive workload
passes; forced workload failure restores276 as intended. All4164 entry-byte
observations match. [Entry checks](entry-bytes.csv). The separate native oracle
remains `results/sch-native-link-20261016-01/baseline-kvm/native/`. Execution uses
the same Linux7.1.8 build6 image, LLVM18.1.3/BPFv4 and unchanged historical2048
subprogram cap. No whole-image batch, timing study or new kernel image.
Individual hits and Linux return/state equivalence remain unmeasured.

P/SC: the four packet joins are cleared; prior native packet/opaque-interface
refusals remain. U/V: `yield_task_fair` reaches a non-writable task through RCU;
`can_migrate_task`'s load test receives map storage where a kernel object is
required. RT: pointer-return entries remain unsupported. Core's earlier
[remaining boundaries](../../../../experiments/sch-file-link/nonnull-fields-20261016/analysis.md) retain their
actual refusals; this step fabricates no authority or caller contract.
Compilation columns reuse WK's preceding807/827 census, not new SCH runs.
The function CSV marks the fresh five-source and278-offer guest scope.

The276-function `current-functions.json.gz` handoff retains all274 preceding
artifact triples and adds two stable triples under `artifacts/`. Three
archives retain exact compiler tools/sources, scoped source/intermediates and
orchestration; inherited SDK binaries retain the preceding compiler archive
as their source reference. [Archives](archives.csv). After feature commit `2947a11bf` was pushed, all three archives passed
readback and the owned build tree was removed. All828 artifact paths remain
for276 functions; zero SCH build trees remain. [Retirement](retirement.csv).
Borrowed artifacts remain in place; no reclaimed-byte claim is made.
