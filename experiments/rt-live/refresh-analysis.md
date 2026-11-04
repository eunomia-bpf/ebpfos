# Retained scheduler delta linked on demand, October 16

**Functions linked in place: kernel/sched139, up from135; peak139 active together.**
Four new independently verified functions link at the next switch point:
`__cond_resched_rwlock_read`, `__cond_resched_rwlock_write`, `sd_degenerate`
and `task_fork_fair`. The previous135 bindings remain installed while the
new wave prepares and publishes. Other image modules are not rerun. Per-call
median/tail and per-function result/state differentials remain unmeasured;
no new timing studies were run.

Raw: `results/rt-refresh-20261016-01/`. Extract using
`refresh_review.py --run RAW --out EXTRACTS`.
[Module counts](../../archive/experiments/rt-live/refresh-data/modules.csv), [all139 linked names and empty per-call
cost cells](refresh-data/functions.csv), [123 candidate source outcomes](../../archive/experiments/rt-live/refresh-data/candidates.csv),
[preparation counts](../../archive/experiments/rt-live/refresh-data/preparation-counts.csv), [guest outcomes](../../archive/experiments/rt-live/refresh-data/arms.csv),
[progress](../../archive/experiments/rt-live/refresh-data/progress.csv), [entry-byte observations](../../archive/experiments/rt-live/refresh-data/entry-bytes.csv),
[journals](../../archive/experiments/rt-live/refresh-data/journals.csv), [bounded BusyBox comparisons](../../archive/experiments/rt-live/refresh-data/workload.csv),
[actual JIT root extents](../../archive/experiments/rt-live/refresh-data/jit-roots.csv) and
[field controls](../../archive/experiments/rt-live/refresh-data/field-controls.csv) retain the observations.

WK's [retained source handoff](../../archive/history/wk-runs/wk-on-demand-link-20261016T0345Z/analysis.md)
identifies123 own-body admissions absent from its preceding RT join. Consume
those exact compressed source inputs from
`results/wk-sched-compiler-refresh-20261016T013806Z/sched/admitted-sources.zip`.
This is a scheduler delta, not a new WK/module or whole-image admission run.
The handoff's native image differs from this runtime image. Every candidate
therefore goes through the existing checked image/field relocation, native
boundary import, publication contracts, physical entry-ABI selection, stock
JIT load and cold direct linker again. WK admission alone is not activation.
The frozen compiler tools and runtime image remain the preceding RT inputs;
this is not a measurement of the latest in-progress compiler/image pair.

Nine candidates independently emit. Four (`dl_bw_alloc`, `dl_bw_deactivate`,
`dl_bw_free`, `local_clock`) already belong to the current135, so resident-name
resolution leaves them installed without reloading their newer artifacts.
The cross-image WK join and current RT cohort differ;123 is not a count of
123 newly linkable symbols. Of the five remaining candidates, four load and
link; `set_next_task_idle` still refuses its pointer-containing `rq` passed
to `__update_idle_core`. The baseline snapshot's two nullable trusted-argument
refusals and its earlier `set_next_task_idle` object also remain native. Thus
four load-refusal attempts represent three distinct functions. None is a
failed differential; none is suppressed or bypassed.

The other114 candidates retain actual preparation refusals:28 image-link,
three native-boundary and83 emission/entry-selection outcomes. Of the28,
13 report a changed native entry prototype,13 disagree with their source
binding and two cannot match source storage type `cpufreq_policy`. All three
native-boundary refusals report `cpu_util` source ABI versus matching-image
FUNC_PROTO. Emission diagnostics include47 register-ABI-lowering needs,
three logical argument layouts, four missing source/native entries,26 roots
with compatible logical ABI but no emitted live native entry, and three
binding/audit failures. Exact source IDs, stages and child diagnostics stay
raw; these cross-image/frozen-tool outcomes are not claimed as regressions
caused by this runtime change. U/P: incompatible storage/native contracts
remain native until their matching image and checked lowering are available.

The producer previously relocated every source authority row before starting
any original. One unrelated incompatible field could therefore gate all ready
functions. It now selects that original's existing owning rows and relocates
them inside its independent preparation. This is the same function selection
the final component metadata join already used, moved before relocation.
Generated helper metadata still comes from the normal field tool. No permission,
type, lifetime, pointer provenance or verifier budget is inferred or relaxed.

A negative control adds one invalid source BTF row owned by the first original.
The former global relocation refuses with6 before any unit starts. The new
producer records that owner's `source-fields` refusal, emits the unrelated
second original and publishes completion. Its executable sections and final
field table equal the preceding object exactly. Two ordinary controls also
match. A real `calc_global_load_tick` writer control preserves all three source
field rows (four final rows including generated metadata) and identical executable sections/table. The initially selected
`dl_bw_alloc` control had zero authority rows, so it is retained raw as a
diagnostic and is not credited as a positive writer control. These are host
metadata/code-generation controls, not differential execution proofs.

Three actual four-CPU KVM guests run separate native Linux, the compiled
cohort and a forced workload failure. The compiled/failure arms first load
and publish135 independently verified baseline functions, then receive the
new source-completion snapshot. The next switch point links all four newly
ready functions together. All139 stay installed across the subsequent two
version updates. Deliberately malformed final exports must refuse before
publication; the second wave's refusal leaves the preceding135 entry bytes
unchanged. Reverse rollback restores all139 original16-byte prefixes and
preserves still-active earlier bindings. Both arms pass1,100 entry-byte
observations with zero controller errors. The extract independently decodes
each installed five-byte `e9 rel32` destination against the actual queried
JIT target. Each arm retains278 JIT dumps/export extents.

The positive compiled run completes25 BusyBox blocks, including two started
after the final139-function cohort/version checks. Every completed block
matches the separate native run: CPU3 offline/online, eight RR workers,
nine interval checks, console/file operations. The failure arm completes17
matching blocks before its workload is killed, then rolls back both waves.
Its425-byte incomplete tail is retained without completed-block credit. All
three guests retain TSC; no timing samples are taken and no kernel fault is
reported. This bounded output comparison and entry-byte evidence do not prove
that every linked function executed or supply per-function result/state
comparisons. No source-state/effect rollback is claimed.

Calls use the unchanged ordinary native entry jump into verified native JIT
code; no framework lock, atomic, ticket, counter, lookup or BPF program-invocation
gate executes per source call. Binding checks and quiescent switch/rollback
work stay cold. Normal JIT body costs and boundary calls remain; empty cost
cells must not be interpreted as zero overhead. Published old graphs remain
resident for suspended frames. No kernel changes, new KOperations, verifier
changes, raised budgets or whole-image eBPF batch are involved.

After the preceding step was pushed, remove six completed stream guest staging
directories (233,917,245 logical bytes), retaining their cited raw outputs and
extracts ([retirement](../../archive/experiments/rt-live/stream-data/retirement.csv)). Current inputs remain under
the same two owned build roots; P's borrowed provider IR is untouched.

The raw `command.json.gz`, `sources/`, per-source `prepare/` logs and `metadata/`
retain exact preparation/source and KVM launch receipts. Reproduce preparation
with `ondemand_prepare.py` on the retained123-source manifest and the recorded
source/target BTF images, declaration list and field authority. Feed its atomic
ready snapshots into the unchanged streaming controller with
`--complete=PATH`; no function-specific setup is required.

After this analysis/extracts were pushed as868f853a7, retire436,123,990 logical
bytes of completed growth guests, failed preparation/intermediates, duplicate
source/authority controls and the two older on-demand/stream raw roots
([retirement](../../archive/experiments/rt-live/refresh-data/retirement.csv)). Their analyses/CSVs were pushed
before deletion. Keep the current139-entry KVM/JIT/refusal evidence for the
active code/contract audit, all emitted object/IR/field inputs, native images,
shared SDK/source pool and borrowed provider IR. Two owned build roots remain.
