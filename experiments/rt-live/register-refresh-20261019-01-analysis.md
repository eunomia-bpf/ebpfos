# Keep native-entry refusal details through preparation and live selection

Raw: `results/rt-register-refresh-20261019-01/`. The shared interface now preserves
structured ABI reports during scratch cleanup,promotes their specific root
reason into preparation results,and delivers `preparation_reason` /
`preparation_stage` with live catalogue refusals. The existing live reason,
errno and eligibility checks remain unchanged. This fixes an observed reporting
bug: **eight actual ABI refusals appeared only as `emit: 1`**. Their retained
register reports already explained the failures;the top-level result and live
reply were losing that explanation. ABI-selection JSON was also discarded.
[Eight changes](../../archive/experiments/rt-live/register-refresh-20261019-01-data/diagnostic-changes.csv),
[all outcomes](../../archive/experiments/rt-live/register-refresh-20261019-01-data/outcomes.csv).

The complete frozen43-name remaining `native_register_limit` class is refreshed
from configured original C through `tools/rt.py source`. **41 compile,9 driver
loads admit,and0 entries prepare/link.** Thirty-one loads stop before verifier
admission because this image lacks the required bpf_trace_run5..9 externs.
Two sysctl conversion functions stop at unresolved indirect calls;one remaining
load rejects a possibly NULL pointer passed to trusted arg4. Those earlier
stops censor entry checks and do not count as advances of the historical class.
This is a fresh scoped application,not a matched WK body-admission comparison.
[Stage counts](../../archive/experiments/rt-live/register-refresh-20261019-01-data/refusal-stages.csv).

Among the nine admitted drivers,seven still need more native argument registers
than the supported compiled entry form can supply. bpf_link_init_sleepable
instead fails source-prototype layout. The unused-tail rule correctly removes
all10 unobserved formals from __probestub_pstate_sample,but that function has no
patch site. No marker,argument check or context refusal is removed,and the
eight before/after preparation eligibility decisions stay native. The reporting
repair exposes seven `native_register_limit` reasons and one
`source_prototype_layout`;it does not make those functions replaceable.
[Entry refusals](../../archive/experiments/rt-live/register-refresh-20261019-01-data/entry-refusals.csv),
[actual register reports](../../archive/experiments/rt-live/register-refresh-20261019-01-data/register-reports.csv).

The dominant argument-zero group remains a separate caller-contract obligation:
native `void *` does not establish the stronger compiled callback object domain,
extent or lifetime. The [existing full-class investigation](../../archive/experiments/p-asm-files/argzero-current-20261019/analysis.md)
already records that boundary. This step leaves it intact and records the full
next43-name class rather than weakening its ABI constraints. A missing patch
site also receives no execution-through-callers credit without such evidence.

A freshly compiled/current-image-checked **existing umount_check control**
tests refusal delivery while a real BusyBox entry is active. The shared named
service links it,receives the complete43-name request with `require_all=true`,
returns ECANCELED and43 individual refusals,and leaves the same control active.
Every refusal carries its actual preparation text and stage. Status confirms
the unchanged selection;unlink and two rollback commands then produce:
`1 → 1(refused batch) → 1(status) → 0 → 1 → 0`.
All5 entry-byte checks match and final native code is restored.
[Full replies](../../archive/experiments/rt-live/register-refresh-20261019-01-data/live/named-commands.csv).

The native boot and all seven compiled-guest BusyBox windows match byte for
byte. Each window mounts/unmounts ramfs while retaining aliases and checking
busy-unmount refusal/data. The observer records32 compiled calls to the control
at its real Linux entry. None of the43 refused functions is published. The
runtime's catalogue refusal remains `not_verified_current_image` with ENOENT;
the new diagnostic fields are descriptive strings,not certificates or authority
to load. Both global and task services carry them through the common interface;
this KVM case exercises global selection. Task helper behavior is host-checked,
not a new per-process KVM execution claim.
[Control calls](../../archive/experiments/rt-live/register-refresh-20261019-01-data/live/functions.csv),
[workload comparisons](../../archive/experiments/rt-live/register-refresh-20261019-01-data/live/named-workload.csv).

There are **four KVM boots**:one43-name source check,one source-control check,
and the separate native/compiled workload pair. Both source guest receipts
contain actual KVM invocations. The pair uses the same L1-enabled image from
P's readonly-import cohort;native is separate without the target program,not a
new upstream-stock build. The retained configured source,source-boundary
plugin and compiler tools are named in the raw commands. Current register-entry
and entry-ABI tools are rebuilt from landed source. This applies existing
unused-tail rules;RT claims no new compiler lowering or body-admission gain.
Inherited verifier semantics/settings,including the disclosed2,048-subprogram
cap versus upstream256,are unchanged.
[Boots and image identity](../../archive/experiments/rt-live/register-refresh-20261019-01-data/boots.csv).

One initial host setup assumption referenced a retired borrowed native-set file;
the matching committed readonly-import catalogue replaces that path. The first
source run completes its KVM check,but its old frozen preparation script rejects
the existing `--native-registry` option. Retrying preparation through the current
shared script reuses the actual verdicts without another source boot. A host
snapshot attempt used a nonexistent compressed ready filename,and an incorrect
report subcommand prints its usage error;neither launches a guest or earns
verification credit. All failures and retries are retained in raw records.

Fourteen host controls pass:four structured-refusal cases,two concurrent-version
cleanup cases,seven complete-selection controls and the actual C++ JSON helper
control. The latter checks that descriptive fields leave the refusal/errno/
applied state intact and ignore emitted rows. These are diagnostics;the actual
kernel publication/refusal/rollback evidence is the workload pair above.

The shared command remains `tools/rt.py batch --interface named`,with explicit
snapshots,command JSON and ordinary workload arguments. It is documented in
the [framework README](../rt-component-runtime/README.md). Extract with:

```sh
python3 experiments/rt-live/register_class_analyze.py \
  --raw results/rt-register-refresh-20261019-01 \
  --out archive/experiments/rt-live/register-refresh-20261019-01-data
```

**Headline gain0;one existing entry active;32 observed control calls;per-call
median/tail unmeasured.** The guest pair takes14.673s for staging,boot,execution
and export,excluding compilation,preparation and report readback. New links per
guest-hour are0 here;this reporting fix is not a throughput or coverage gain.
The frozen linked union stays3,681 under this step's own delta.
[Headline](../../archive/experiments/rt-live/register-refresh-20261019-01-data/headline.csv),
[summary](../../archive/experiments/rt-live/register-refresh-20261019-01-data/summary.csv).

The bounded journal/per-process checks remain available,but full PoCs5/6 are
unaccepted:private fd/map cleanup in native bootstrap code is not an admitted
mutable writer or generic inversion of shared state,and native SQLite performs
its own undo. No further same-wrapper lifecycle check is counted as a completed
PoC or a new replaceable function. The earlier immutable mixed-policy benefit
remains separate;this entry-class step adds no timing study or policy-benefit
claim. Next coverage work needs real caller/argument contracts or an entry ABI
that handles the still-used formals,with verification preserved.

The reporting fix is landed as `fadce2095`;the separate refresh evidence and
historical-directory correction are landed as `1e423bd43`. The first publication
reused the earlier register-class report/data directory. That naming mistake
was corrected by restoring the earlier report and all22 historical CSVs byte
for byte from its parent commit,and moving this43-name refresh to its own
`register-refresh` namespace. The17 newly generated core CSVs are the current
refresh;historical tables are not included in its readback count. Surviving
earlier raw files and collision-era receipts are retained together in
`earlier-and-collision-receipts.zip`;that archive does not reconstruct any
older top-level filename overwritten before the collision was detected.

After both evidence commits were pushed,the inactive own nested build and
expanded receipts were retired:3,818 regular files,32 symlinks and107,271,782
logical bytes,including1,736 earlier/collision-directory regular files. These
are logical removed bytes,not a net disk-space claim. Borrowed SDK/image inputs
are untouched;the two remaining RT build roots are below3GB each.
[Retirement](../../archive/experiments/rt-live/register-refresh-20261019-01-data/retirement.csv).

The raw directory retains `inputs.zip`,`outputs.zip`,the earlier-receipt archive,
member SHA256/kind manifest `archives.json.gz`,and `retirement.json.gz`.
All archive CRCs and member hashes pass. Extracting `outputs.zip` to a temporary
repository-shaped directory and running the command above with `--raw` pointing
to that extracted run reproduces all17 core CSVs exactly,before and after
retirement,with zero compiler/KVM invocations. For a new KVM run,restore inputs
at their repository-relative paths,preserving archived Unix executable modes
and symlink contents as links;the unchanged borrowed SDK/image paths in the
recorded commands are also required. Ordinary ZIP extraction suffices for the
offline output-only readback,not for executable/symlink restoration.

On the later compiled-memory step `8353534b2`, retired this run's pushed
outputs.zip (16,533,633 bytes) after all 17 core CSVs reproduced byte-for-byte.
The analysis, extract, inputs.zip and earlier-and-collision-receipts.zip remain.
Earlier statements about complete output replay describe the pre-retirement
state;this old outputs.zip is no longer present. See the later
[retirement receipt](../../archive/experiments/rt-live/memory-imports-20261019-01-data/retirement.csv).
