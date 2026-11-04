# Process tables and independent evolution

The [lifetime follow-up](ownership-analysis.md) checks the last-mapping owner,
partial preparation and failed response copying with the same process phases.

Two BusyBox groups now select immutable function tables through their own
inherited descriptor tables. They use the same open device file and also
fresh opens; the device file no longer selects a policy. Each new mapping
resolves the calling process's selected table once and pins it. Linux's own
VMA splitter then calls the existing operations slot with no process lookup,
version branch or invocation wrapper. Other Linux code and layouts are shared.

Raw: `results/pp-process-tables-20261016-01/`.
[Phases](../../archive/experiments/pp-process-versions/process-data/phases.csv), [outcomes](../../archive/experiments/pp-process-versions/process-data/outcomes.csv),
[costs](../../archive/experiments/pp-process-versions/process-data/costs.csv). Reproduce with `run.py --process-views
--reuse-objects PRIOR_SOURCE_RAW --work SMALL_BUILD --out NEW_RAW`, then
`process_report.py --run NEW_RAW --out EXTRACTS`.

One four-CPU KVM guest runs the compiled policies; a separate native guest
runs the same operations with native C policies. Both pass360 fresh-mapping
checks in20 workers and20 fork children, plus10 checks on untouched mappings
created before evolution. Workers move among all four CPUs, alternate the
shared inherited device file and fresh opens, and execute through BusyBox.
Both groups synchronize at every phase. Their selected versions progress
`(0,1) -> (1,1) -> (1,0) -> (0,0) -> (0,1)`: one group evolves or reverts
without changing the other. Old objects retain their creation policy.
Eight compiled cold refusals include missing/unrelated process tables and
the preceding helper, return-width, root, native-type, descriptor and version
refusals. Normal module removal completes after the objects and views close.

`function_views.h` builds on RT's existing pure-function contract. It owns
all verified program references in an immutable table, publishes only after
every member is prepared, and represents the table by an anonymous file.
The caller chooses a descriptor slot when creating the process; Linux's
normal fork, exec and descriptor operations carry it thereafter. A mapping
holds a file reference, so a later descriptor replacement cannot change or
free its table. All ABI/global-verification/context checks remain cold.
This uses no new task field, fork hook, context-switch hook or verifier rule.
The diagnostic consumer uses descriptor127 and one typed policy slot; those
choices are outside the generic table interface.

The [object extract](../../archive/experiments/pp-process-versions/process-data/objects.csv) records unchanged bytes.
Both programs are the unchanged objects from the preceding original-Linux-IR
run: deny is original special_mapping_split, allow is the intentional policy
for fixture-private pages. Both are freshly verified; no verifier verdict is
reused. The same Linux7.1.8 #63 GCC13.3 image and matching b809cfaaf37b headers
apply. Clang18.1.3 emitted these objects. Original/evolved load programs
process6/8 instructions, with independent global verification and unchanged
1,000,000 limit. No whole-image batch or source-body rewrite runs here.

TSC remains2,200,000kHz. In1,024 windows of1,024 calls per version, callback
plus-loop median is9.551ns compiled and12.832ns native. Compiled window p99
is48.61/59.25ns; the largest allow window is3312.70ns and remains in the CSV.
These are batch-normalized costs in separate guests with one resident copy,
not single-call tails or a speedup proof. Table lookup/pinning happens outside
the measured callback loop and at mapping creation; mapping-creation cost is
unmeasured. Version selection adds zero instructions to ordinary callbacks.

This advances from per-device selection to an actual inherited process table
and independent process evolution. It still covers one memory policy on
private diagnostic mappings. Arbitrary direct kernel calls, ordinary anonymous
mappings and shared scheduler state require their own caller/ownership route;
this does not claim a task-wide override of those paths.
