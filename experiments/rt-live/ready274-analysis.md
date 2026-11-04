# Link the checked affinity-mask publication

**274 functions linked in place together (+1):232 kernel/sched plus42 across
11 other source modules.** Canonical BusyBox membership remains69/1,012.
These are installed bindings, not execution counts.
[Every binding/cost column](../../archive/experiments/rt-live/ready274-data/functions.csv),
[modules](../../archive/experiments/rt-live/ready274-data/modules.csv), [intake](../../archive/experiments/rt-live/ready274-data/ready-intake.csv).

Take the sole newly ready name, set_cpus_allowed_common, from SCH's
[non-null stored-value handoff](../sch-file-link/nonnull-fields-20261016/analysis.md).
Its compiler checks the loaded mask before storing into task_struct.cpus_ptr,
whose existing image contract requires non-NULL. The producer's old compiler
refusal and other refused candidates remain in its analysis; RT grants no
pointer type, trust, lifetime, field permission or read promotion. No source
operation is replaced with an always-trapping substitute. Every273-entry
resident selection stays unchanged. [Residents](../../archive/experiments/rt-live/ready274-data/retained-residents.csv),
[candidate](../../archive/experiments/rt-live/ready274-data/candidates.csv).

Rebase the arrival to the existing execution image with the frozen C++ image,
field, ABI and emitted-entry tools. Its480-byte BPF text and authority table
remain identical to the producer's input. Read-only section extraction uses a
distinct output ELF. [Rebase](../../archive/experiments/rt-live/ready274-data/rebase-census.csv). Build the common
controller/manager directly from the merged274-name snapshot using the
[ready-set capacity builder](single-journal-analysis.md). No source-function
adapter, per-function configuration, kernel change or capacity/budget override
is added. The kernel's existing allocation-sized interface is unchanged.

Raw:`results/rt-ready274-20261016-01/`. Three fresh four-vCPU/2GB KVM boots run
native Linux separately, normal switching and forced workload failure. Both
compiled arms independently admit/link274, keep274 active together and restore
all274, with zero load, offered-cold, selected-cold and controller errors.
The273 resident names publish under one journal. All newly ready names (one)
publish at the next switch point under one arrival journal, without awaiting
the enclosing module. Both journals transition to the second loaded generation;
failure restores them in reverse order. All273 duplicate observations retain
the existing graphs. [Arms](../../archive/experiments/rt-live/ready274-data/arms.csv),
[journals](../../archive/experiments/rt-live/ready274-data/journals.csv), [progress](../../archive/experiments/rt-live/ready274-data/progress.csv).

All4,378 entry-byte checks pass: actual first/second direct-JMP targets,
invalid-arrival preservation, reverse rollback and native-byte restoration.
[Entry bytes](../../archive/experiments/rt-live/ready274-data/entry-bytes.csv). Native completes two BusyBox
blocks; normal completes38, including two at274; forced failure completes36
plus299 partial bytes. Every complete body equals separate native Linux; the
partial tail is not credited. [Workload](../../archive/experiments/rt-live/ready274-data/workload.csv). Scheduler
state/layouts stay in place. Stock batch text patching and each following
stop-machine publication point are unchanged; text writes do not all occur
with CPUs stopped. Published old graphs remain retained for suspended frames.
Full stack drain, physical retirement, source-effect undo and layout migration
remain open. General later-snapshot version updates remain open; old names are
deduplicated, not silently replaced by older producer artifacts.

The static machine-code census contains180 decoded instructions. The compiled
root has82 instructions/302B; the native root has25/93B **and calls a24/94B
software population-count helper**. That helper must be retained when assessing
the native path. The generic reader now includes direct native callees of the
compared bodies, even when BPF inlines the corresponding work. This is a
bounded one-hop census plus its existing tail-forwarder walk, not an unbounded
native closure. Here the added helper has no further callees.
[All extents](../../archive/experiments/rt-live/ready274-data/code-counts.csv), [every instruction](../../archive/experiments/rt-live/ready274-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/ready274-data/calls.csv).

All82 JIT instructions are individually categorized:
[attribution](../../archive/experiments/rt-live/ready274-data/instruction-attribution.csv),
[counts](../../archive/experiments/rt-live/ready274-data/attribution-counts.csv).

| Static category | JIT instructions |
|---|---:|
| Entry/frame and return |8|
| Object/value null checks and cold terminals |18|
| Probe address checks and zero paths |16|
| Flag selection |8|
| Inlined software population count |19|
| Source memory/control |13|

The native root/helper total49 instructions. Its entry/frame/return category
has7, flag selection4, population-count call/helper25, and other memory/control
13. This accounts for the static difference of33:1 entry/frame,18 checks,
16 probes,4 flag-selection instructions and6 fewer instructions from inlining
the population count. Static totals include mutually exclusive branches and
cold terminals; they are not an executed-path count or cycle attribution.

The migration path checks the incoming task/context and the loaded mask before
publication. The regular path separately checks loaded masks before reading
source memory. Two untrusted pointer loads retain stock x86 probe address-range
checks; checking non-null does not establish trust. The flags use load/AND/test
sequences rather than native testb. The masked i64 ctpop remains a64-bit software
sequence; a stock InstCombine diagnostic also leaves that intrinsic unchanged.
That host diagnostic is retained under stock-instcombine/, was not loaded or
executed, and receives no optimization credit. This intake removes no body
instruction or safety check and claims no performance improvement.

Three decoded direct native caller edges are retained: set_cpus_allowed_fair,
set_cpus_allowed_dl and init_idle. Scheduler-class table entry paths remain
indirect; they are not invented direct edges. [Callers](../../archive/experiments/rt-live/ready274-data/native-callers.csv).
These static caller/body dumps and original-entry byte checks do not establish
observed stacks or that this function executed during BusyBox. The frozen1,012
name CSV reproduces all prior69 membership flags; the new affinity root is
outside that canonical membership set.

The framework still installs one direct entry JMP, resolving bindings only
on its cold path. No manager call, lock, atomic, lookup, version check, ticket,
counter or argument-frame adapter enters ordinary source calls. Existing JIT
frames/checks and source work stay. Per-function hits, return/state differentials,
failed individual differentials and median/tail costs remain unmeasured; cost
columns are blank and new timing samples are zero. Whole-workload equality is
not a per-function state-equivalence proof. Prior EV observations keep their
original cohorts; no new timing study or whole-image batch runs here.

The actual image is the retained f01585d73/P native aggregate, with separate
Linux7.1.8 build6 native oracle, frozen SCH compiler tools and LLVM18.1.3/BPFv4
source objects. The cold manager uses the existing BPFv3 builder settings.
The historical2,048-subprogram cap is unchanged; this is not pristine upstream
256-budget evidence. No kernel/verifier/JIT rule, new KOperation or budget
change is introduced. The only RT product change is the native-callee report fix.

Selected manifest:`results/rt-ready274-20261016-01/current-functions.json.gz`.
The new source triple remains in this run's artifacts;273 residents keep their
prior RT-owned paths. The current274-entry controller/manager are promoted to
`.build/rt-whole-scheduler-20261016-01/arrivals/ready274/`; the actual image stays
`results/rt-export-symbol-20261016-01/execution-image/`. Frozen sources, binaries,
new input triple, producer/readback recipes and inspection sources are retained
in inputs.zip. Finished build scratch retires after publication.

After feature84534f572 and its extracts were pushed, retired finished
ready274 scratch (1,709 files/250,227,207 logical bytes) and preceding
single-journal verifier/guest-transport bulk (1,094 files/6,440,691 logical
bytes). The [inventory](../../archive/experiments/rt-live/ready274-data/retirement.csv) totals2,803 files/
256,667,898 logical bytes, not measured filesystem reclamation. The complete
per-file plan preceded deletion. All274 selected triples, promoted ready274
controller/manager, actual execution image, frozen source/code/control evidence
and this latest complete KVM output remain. No active input was removed; two
RT build roots remain. No execution, count or performance result changes.

After [RT276](ready276-analysis.md) feature9293141f4 and extracts were pushed,
retired this run's superseded verifier/guest-transport bulk only:1,100 files/
6,617,849 logical bytes. [Successor inventory](../../archive/experiments/rt-live/ready276-data/retirement.csv).
Selected triples, code/JIT dumps, source/controls and compact readbacks remain;
the successor retains the latest complete276-entry KVM output.
