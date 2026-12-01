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
not a fresh census of concurrent workstream changes.

All65 names use the public `tools/rt.py source --component-closure --through run`
interface. **39 compile,12 completely admit,7 prepare,5 link.** Pipe accounts
for33 compiled/8 admitted roots; allocation-related roots compile7/admit4,
with four source names shared between lists. This is a multi-input refresh
relative to the Oct18 report,not a causal compiler delta or independent own-body
census. [Counts](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/baseline/source-counts.csv),
[all outcomes](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/baseline/outcomes.csv).

The separate native/compiled KVM guests exercise continuous ordinary BusyBox
FIFO opens,reads,writes and digest checks onCPU1. Five existing helpers settle
**5→0→5→0**,25 entry-byte checks pass,six foreground windows match native and
both background workloads drain successfully. `pipe_unlock` has1,698 compiled
calls:72 onCPU0 and1,626 onCPU1. These are bounded entry witnesses,not an
individual-function equivalence proof or a timing measurement. **New own-entry
names0; frozen union3552 unchanged.** Complete pipe and allocation units remain
unaccepted,and per-call median/tail remain unmeasured.
[Journal](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/baseline/live/readback.csv),
[function observations](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/baseline/live/functions.csv),
[FIFO checks](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/baseline/background.csv).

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
[Provider refusals](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/baseline/provider-refusals.csv),
[all refusal classes](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/baseline/refusal-classes.csv).

No verifier semantics/budgets,native permissions or field authority are changed.
The source products are retained for the next generic class replay. Two RT build
roots remain below3GiB; prior pushed retirement362,585,942 bytes is already
recorded by48fd3bfa0. No new files are retired before this analysis/extract is
pushed.

## Generic source-interface repair and later failures

The baseline above is pushed as848cc0def before the repair. The shared LLVM
source comparer now normalizes DW_ATE_signed_char/unsigned_char to the
corresponding integral encodings used by BTF reconstruction. Width,signedness,
field/member layout,annotations and calling-convention checks remain. It does
not infer pointer trust,lifetime or completeness from this representation match.
The same actual source products,image and all other tools are retained;only the
existing compiled-import binary is rebuilt with that header repair.
Ninety-eight integer-encoding controls and seven annotation controls pass;
27 framework controls pass,including the new reporting regression.
[Controls](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/controls.csv).

**All five observed pipe_lock source-interface refusals clear together.** Their
real compiled bodies join using the existing ABI checker. The five complete
objects still refuse stock load: three miss stream_open/init_wait_entry,one
fails trusted-pointer requirements,and one fails the wait-queue argument
contract. The incomplete round_pipe_size_ul source record still refuses.
No field/prototype/context obligation is waived. **Complete admission remains
12,new own-entry links0,frozen union3552 unchanged.**
[Actual joined-graph failures](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/final/provider-joins.csv),
[all current refusal classes](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/final/refusal-classes.csv).

This exposed a framework reporting bug: after an unsuccessful joined graph,
source_providers retained the old refused caller and its native-call failure.
A previously refused caller now reports the actual new graph's verifier stop;
an admitted caller still keeps its admitted version if a speculative join
fails. The final public-pipeline replay includes this repair. All12 prior
complete admissions retain. Five safe entries again settle5→0→5→0,with25 byte
checks,six native-equal foreground windows,1,679 compiled pipe_unlock calls and
256 native/2,392 compiled FIFO digest checks,all passing. Costs and individual
function equivalence remain unmeasured;there is no new timing study.
[Final journal](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/final/live/readback.csv),
[function counts](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/final/live/functions.csv),
[background checks](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/background.csv).

## Complete-selection controls under the workload

The same shared interface next requests all46 pipe members with require_all,
then all23 allocation-related members with require_all. Both return
**-ECANCELED with zero applied bindings and an empty active set**. A rollback
after each correctly returns-ENOENT:the rejected request created no journal.
A subsequent best-effort request revalidates the five eligible helpers and
rolls them back normally. This checks refusal of an incomplete selection;
it is neither atomic visibility of all independent entry patches nor completed
replacement of either functional path. The allocation23 request is still the
retained subset,not the full305-root allocation component.
[Every request](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/complete/requests.csv),
[every component-member refusal](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/complete/outcomes.csv).

The initial negative-control input omitted expect_errno=-125. The kernel
returned the correct refusals,but the shared reader rejected that run because
its default expectation is success;complete-command-result records rc1 and
remains unaccepted. The corrected explicit negative expectations are replayed
in fresh separate native/compiled KVM guests,with rc0. Eight checked commands
settle0→0→0→0→5→0→5→0;25 byte checks,ten native-equal foreground windows and
all FIFO checks pass. There are1,630 observed compiled pipe_unlock calls
(1,558 onCPU1). No new linked or witnessed names are claimed.
[Checked complete-request journal](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/complete/live/readback.csv),
[process checks](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/complete/background.csv).

The complete-unit and broad mutable-state/two-implementation acceptance gaps
remain open. The next barriers are actual checked native interfaces and pointer
trust/ownership,not representation spelling. This scoped class repair adds
zero headline names;the preserved later failures explain why.

Disk:after38785dce2 and9afbd655f were confirmed pushed,retire3,548 inactive
raw files,67,513,238 bytes,largest files first. Keep the native72 declaration
input and all build/source/image inputs used by this active replay. Raw for
this new run remains until its analysis and extracts are pushed.
[Retired paths](../../archive/experiments/rt-live/functional-provider-class-20261019-01-data/retirement.csv).
