# On-demand BusyBox linking, October16

**Functions linked in place:181, up from140, active together under BusyBox.**
The scheduler retains140;41 new entries span11 other source modules. Canonical
BusyBox-path membership grows8→49/1,012 (4.84%). These are installed entry
bindings, not49 captured source executions. Per-function state/result
comparisons and per-call median/tail costs remain unmeasured; no new timing
study runs. [Module counts](../../archive/experiments/rt-live/busybox-link-data/modules.csv),
[scope](../../archive/experiments/rt-live/busybox-link-data/scope.csv), [all181 entries and cost cells](../../archive/experiments/rt-live/busybox-link-data/functions.csv).

Raw: `results/rt-busybox-link-20261016-01/`. Extract with
`python3 experiments/rt-live/busybox_link_review.py --run RAW --out EXTRACTS`.
[Guest outcomes](../../archive/experiments/rt-live/busybox-link-data/arms.csv), [progress](../../archive/experiments/rt-live/busybox-link-data/progress.csv),
[journals](../../archive/experiments/rt-live/busybox-link-data/journals.csv), [entry bytes](../../archive/experiments/rt-live/busybox-link-data/entry-bytes.csv),
[BusyBox blocks](../../archive/experiments/rt-live/busybox-link-data/workload.csv), [actual JIT extents](../../archive/experiments/rt-live/busybox-link-data/jit-roots.csv),
[95 candidate outcomes](../../archive/experiments/rt-live/busybox-link-data/candidates.csv) and
[raw refusal extracts](../../archive/experiments/rt-live/busybox-link-data/refusals.csv) retain the distinctions.

Inputs are the completed WK BusyBox open-boundary table, compiler c7ed97a6e,
image7619d6a242d9, and its retained typed sources under
`results/wk-busybox-open-scope-20261016T025403Z/`. Of102 retained sources,100
are own-body-admitted in the completed1,012-root table; five are already linked.
The two other archive members receive no admission credit. The95 new admitted
inputs are selected automatically by table/name join, with source-folder modules
read from their actual definition's debug file. The first extraction incorrectly
searched the debug display name; resolving the definition's `!dbg` identity fixes
that diagnostic without altering IR. This is a scoped BusyBox consumption step,
not a new1,012-root compilation or whole-image batch.

The preceding RT image, native importer, typed-global storage passes and entry
compiler remain inputs. They use the image's real globals and per-CPU storage,
not private substitutes. The historical2,048-subprogram image limit remains;
no verifier budget or rule changes, and no upstream256-budget claim is made.
Independent source and emitted ABI checks, registered native prototypes, source
field authority and cold entry checks still apply. Preparation emits52 initially;
43 retain relocation/emission/entry refusals. After the defect below is caught,
50 emit; seven loads and two cold links refuse, leaving41 new bindings. The
failed source-level comparisons remain unknown for functions that never run.

The first attempt reaches inherited **RLIMIT_NOFILE1024** while holding both
copies of the140 resident objects and preparing arrivals. Actual loads and cold
opens return `-EMFILE`; the new wave's manager cannot load. It publishes no new
entries and restores140; this is a failed controller arm, not growth.
[Trial](../../archive/experiments/rt-live/busybox-link-data/fd-limit-trial.csv). The generic cold controller now
raises its soft limit to its existing hard limit before loading, measured
1024→4096 in both final guests. [Readbacks](../../archive/experiments/rt-live/busybox-link-data/fd-limits.csv).
No hard limit, verifier limit or source-call instruction changes. The first
controller rebuild omitted the L1 UAPI include and fails; the corrected build
uses the existing SDK interface and static LLVM support linkage. A launcher
then fails on the absent binary before any guest, and a rename helper reports
an already-moved log; both host diagnostics are retained separately.

With descriptors available, the initially emitted cohort **faults at the real
`d_lru_del` entry**. The actual JIT RIP is
`bpf_prog_c51735a41a7fe093_d_lru_del+0x8e/0x90`, an invalid-op path. The serial
retains instruction bytes and the later recursive fault; there is no complete
guest result or successful rollback from this arm. It receives no successful
activation count. [Failed execution](../../archive/experiments/rt-live/busybox-link-data/failed-execution.csv).
The host terminates this owned faulted VM; subsequent transport watches for
an existing Oops/panic marker and terminates early rather than waiting240s.

Direct inspection finds `br i1 poison` already in WK's retained input and still
in final IR, followed by a checked native `list_lru_del` call whose fourth
argument is poison. That declaration marks the argument `readnone` and
`ebpfos.address.value=unused`, with no noundef requirement. Passing an ignored
poison argument alone does not establish UB; consuming it in a generated branch
is the defect. The root has changed dentry/per-CPU state before trapping, so
restoring entry bytes would not reverse those effects. P/U/V/WK: repair that
checked-use lowering in fresh sources; RT cannot choose a branch or invent
an original value to repair these already-invalid inputs. Original input,
final IR, the complete fault serial and the ordinary native image are retained.
Verifier acceptance and a matching entry signature do not establish source
equivalence.

The common C++ library audit now reports literal poison/undef control operands
and noundef call arguments before emission. Existing caller-closure selection
propagates these failures without changing source instructions, arguments or
verifier semantics. Both `d_lru_add` and `d_lru_del` refuse; their native entries
stay installed in the final arm. All140 baseline objects pass the same audit.
[Baseline audit](../../archive/experiments/rt-live/busybox-link-data/baseline-undefined-audit.csv),
[seven compiler controls](../../archive/experiments/rt-live/busybox-link-data/undefined-controls.csv).
Defined variable branches, optional arguments and overwritten aggregate poison
fields remain accepted controls. The first host test build missed Module's
complete definition; its failure and corrected build are retained. This finite
sink audit is a diagnostic, not a general absence-of-UB proof. All50 surviving
ELFs and field tables are byte-identical to their original preparation.
[Unchanged executables](../../archive/experiments/rt-live/busybox-link-data/unchanged-executables.csv).

The final four-vCPU/2GB KVM compiled arm publishes140, then every41 eligible
arrival together at the next switch point. An invalid final export preserves
the earlier140. Every181 entry updates to its second independently loaded copy;
all actual E9 targets and final restored16-byte native prefixes match. Each
compiled arm checks1,325 observations,2,650 in total. One normal run restores
all181 after24 complete BusyBox blocks, including two begun after the full
cohort/version checks. Every complete block matches two separate native-Linux
blocks: CPU3 offline/online, eight RR workers, nine RR interval checks, file,
console and process/signal work. The forced-failure arm completes22 matching
blocks, kills the workload and restores181; its25-byte partial tail receives
no complete-block credit. Both final arms report zero controller errors and
no kernel fault. All complete arms retain TSC, without collecting timings.

`ondemand_run.py` packages successive cumulative ready snapshots and launches
the same framework and workload for each; there are no function-specific drivers
or argument fixtures. Ordinary native/compiled callers still reach one direct
native-entry JMP into the stock JIT body. The load driver and publication manager
are outside source calls, with no framework lock/atomic/table/ticket/counter
on that path. Actual machine-code dumps exist for both versions of all181
entries in both final arms. Frame/read-helper instructions discussed in the
[preceding static audit](register-analysis.md) remain; no claim that their costs
have vanished follows from this growth. Retained graphs protect suspended old
frames; stop-machine completion and entry restoration do not prove physical
code retirement, all-function execution, or reversal of source effects.

After `42f6664dd` is pushed, retire **527,578,462 logical bytes** from completed
BusyBox guest/preparation builds, duplicate selected sources and the preceding
published `rt-register-20261016-01` raw root. [Retirement extract](../../archive/experiments/rt-live/busybox-link-data/retirement.csv).
The current raw retains the actual fault serial, both rejected typed inputs,
small preceding code-audit handoff and181-entry JIT exports for the active
compiler/call-path follow-up. Keep50 final arrival objects/IR/fields and all140
preceding linked inputs, the cold controller/tools and borrowed provider/SDK;
there remain only two RT build roots. No active guest input is removed.

After the following [private-call compaction](private-arguments-analysis.md) is
pushed, this run's raw outputs retire. Its committed analysis/CSVs remain, and
the still-needed poison input/final IR/fault serial move to
`results/rt-private-args-20261016-01/prior-poison/`; current JIT/caller evidence
is retained in that newer raw. No active guest input is removed.
