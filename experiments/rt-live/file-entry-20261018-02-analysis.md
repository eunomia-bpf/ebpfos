# Unused user-address inputs at real file entries

Raw: `results/rt-file-entry-20261018-02/`.

The preceding112-entry cohort includes three successful verifier loads followed
by an L1-EPROTOTYPE refusal:read_null,write_full andwrite_null. Their unused
user-buffer formals retain `arg:address` declaration metadata. The existing
zero-word argument ABI accepted untrusted memory metadata but left these
unobserved pointer inputs physically typed. This carries a user-pointer type
difference into the final native contract even though the body never observes
that argument. Preserve L1's exact check and erase only the unused physical
capability through the existing compiler rule. Logical source types and tags,
argument-producing effects and explicit context contracts remain;an observed
address or unused arg:ctx control still refuses. No verifier,kernel,budget,
KOperation or per-call framework operation changes.

All112 previous emissions replay from identical source bytes with identical
frozen tools except freshly built before/after argument passes. All112 baseline
load objects also match the preceding committed cohort. Only those three load
objects change;both arms independently admit112 complete objects and emit112
native-entry candidates. Every emitted candidate is offered by the same
`python3 tools/rt.py batch --interface named` command. Separate native Linux
oracles boot for the before and after runtime arms. This is a scoped replay,
not another whole-image census or a per-function runtime adapter.

The baseline links38 of112;the repaired arm links41 together. The only new
names are read_null,write_full andwrite_null,raising the checked whole-image
union **3,381→3,384**. Both arms unlink,roll back to their selected cohort,and
roll back to native. All190 baseline and205 repaired entry-byte checks match.
[Before](../../archive/experiments/rt-live/file-entry-20261018-02-data/before/headline.csv),
[after](../../archive/experiments/rt-live/file-entry-20261018-02-data/after/headline.csv),
[paired source/object/admission results](../../archive/experiments/rt-live/file-entry-20261018-02-data/paired.csv).
The union is across scoped runs,not3,384 simultaneous activations.

Each workload window performs536 file/pipe/memfd/copy checks and48 additional
BusyBox /dev/null and/dev/full checks. Both final pairs pass3,504 checks each,
7,008 combined,with native-equal output in every window. Removable counters
on the three changed entries record32 ordinary BusyBox calls each,96 total.
The other38 linked entries get no new individual witness. All per-call timing
and individual function differential cells remain unmeasured;no new timing
study runs. [Observed calls/cost cells](../../archive/experiments/rt-live/file-entry-20261018-02-data/observed.csv),
[41 bindings](../../archive/experiments/rt-live/file-entry-20261018-02-data/after/live/functions.csv),
[current common union](../../archive/experiments/rt-live/file-entry-20261018-02-data/current-union.csv).

The shared report previously parsed the successful candidate verifier log as
if it explained a subsequent L1 refusal,producing cold_link:no_diagnostic and
an instruction-count line as the reason. It now parses verifier diagnostics
only for actual program-load admission failures. A later cold ABI refusal
retains its acknowledged entry_check reason and errno-EPROTOTYPE. The fresh
baseline reproduces all3 such refusals;the repaired arm removes all3. Both
arms retain the same71 actual program-load refusals,fully classified.
[Baseline refusals](../../archive/experiments/rt-live/file-entry-20261018-02-data/before/refusal-classes.csv),
[repaired refusals](../../archive/experiments/rt-live/file-entry-20261018-02-data/after/refusal-classes.csv).
No successful load is relabeled a verifier stop.

The argument suite passes27 positive/41 excluded shapes,including the new
unused-address acceptance,observed-address refusal and unused-context refusal.
The before-plugin suite also passes with the new address case excluded:
26 positive/42 excluded. All11 shared source/cohort/report reader controls
pass. [Controls](../../archive/experiments/rt-live/file-entry-20261018-02-data/controls.csv). Caller effects,
logical prototype preservation,escaped-callable refusals,body rechecks and
repeat lowering remain in the full suite.

The first bootstrap capture omitted the field-authority header outside the
runtime directories and failed before any guest. Capture the complete
committed relative source/header tree for the rebuilt controller;another
workstream's pending task-service edits are not consumed. The first native workload
in each pair then failed before publication:BusyBox printf returns0 after
writing to/dev/full on this build. An exact host control reproduces it,while
BusyBox dd returns1 and reports the write failure. Change this fixture to dd,
retain the failed native outputs,and rerun both complete native/compiled pairs.
No failed attempt gets link or differential credit.
[All8 actual KVM boots and the host failure](../../archive/experiments/rt-live/file-entry-20261018-02-data/attempts.csv).

All guests use the retained L1-capable Linux7.1.8#6 image,
bzImage SHA256`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`,
with4 vCPUs,4GiB for independent admission and2GiB for runtime.Native oracles
boot separately with no publication. LLVM/Clang18.1.3 and the existing limits
remain;all call,layout,tag and native-context checks remain authoritative.
The functions keep their original algorithms and state layout;this establishes
no layout migration,joint state/effect rollback,arbitrary in-flight retirement,
or different shared-state per-process algorithms. PoCs5/6 stay unaccepted.

The [largest-first published-raw retirement](../../archive/experiments/rt-live/raw-retirement-20261018/analysis.md)
was pushed as `1a1911ba7`;its historical raw archives are no longer available.
This active step retained its exact112 inputs before retirement. Under the
maintainer's keep-only-active-inputs instruction,its own build and expanded raw
will also retire after this analysis and all key tables are pushed. No large
new replay archive is retained in place of deletion.


After `eb03e1133` pushed this complete step,retirement removes23,757 files
from its sole build and raw directory:489,201,664 summed allocated path bytes,
not measured net free space. No reader has an open artifact in either root.
No large replay archive is retained,and the raw path cited above is now
unavailable. The committed paired/admission/refusal/workload/entry/counter
extracts remain the execution records. Common coverage readback still has
exactly3,384 linked names and243 witnesses after deletion. RT build trees:0.
[Retirement](../../archive/experiments/rt-live/file-entry-20261018-02-data/retirement.csv),
[post-deletion readback](../../archive/experiments/rt-live/file-entry-20261018-02-data/post-retirement.csv).
