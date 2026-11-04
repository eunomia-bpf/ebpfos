# Remove strong compare-exchange Boolean materialization

Current correctness follow-up: [share the expected SSA value](atomic-stability-analysis.md) before adding its branch use. The first rule lacked that LLVM undefined-value handling; the corrected compiler passes13 controls and reproduces all three actual optimized ELFs byte for byte. Fresh KVM retains230 bindings and the same13-instruction reduction.

**230 functions linked in place together:188 kernel/sched plus42 across11
other source modules.** The count is unchanged; three existing entries now
use smaller compiled bodies. Canonical BusyBox membership remains60/1,012.
[Every binding and per-function cost columns](../../archive/experiments/rt-live/atomic-branch-data/functions.csv),
[module counts](../../archive/experiments/rt-live/atomic-branch-data/modules.csv).

The preceding [instruction audit](descriptor-analysis.md) identified success
Boolean materialization in both scheduler mutex entries. This step scans the
entire current230-entry set automatically, applies one ordinary LLVM rule to
all matching sites and switches all230 in one journal. Three sites change:
sched_domains_mutex_lock, sched_domains_mutex_unlock and deactivate_super.
The other227 inputs have no applicable site. [Source census](../../archive/experiments/rt-live/atomic-branch-data/source-census.csv).
This is the retained scoped runtime set, not a whole-image admission batch.

For a strong integer cmpxchg, success means its returned old value equals the
expected operand. The late rule replaces extractvalue index1 only when its
executable consumers are conditional branches, using extractvalue index0 and
that equality. It retains the actual atomic instruction, ordering, volatility,
alignment and metadata. No second atomic or memory read is added. Weak
cmpxchg can fail spuriously; it stays unchanged. Non-branch/mixed consumers,
other widths and non-BPF targets stay unchanged. The normal component ELF
preparation invokes the rule automatically after scalar cleanup, before stock
llc code generation. There are no source-function names or per-function
runtime adapters in the rule.

Ten controls cover32/64-bit strong cases, volatility, acquire/release ordering,
weak/weak-volatile operations, value/mixed uses, another target and a narrow
width. They preserve one atomic, its metadata and flags, and repeated
application is idempotent. All21,730 bounded host before/after return and
memory-state pairs agree. These are host controls, not KVM source-function
execution or a proof over arbitrary callers. [Controls](../../archive/experiments/rt-live/atomic-branch-data/checks.csv),
[host comparisons](../../archive/experiments/rt-live/atomic-branch-data/host-pairs.csv). The full normal product
pipeline reproduces each of the three actual candidate ELF files byte for
byte; authority tables remain identical. [Product replay](../../archive/experiments/rt-live/atomic-branch-data/product-replay.csv).

Raw: `results/rt-atomic-branches-20261016-01/`. Three owned four-vCPU/2GB KVM
boots run native Linux separately, normal switching and forced workload
failure. Both compiled arms freshly load all230 old/new pairs with zero
load refusals, zero cold-link failures and zero controller errors. One
journal publishes the first generation, switches to the second while BusyBox
and scheduler workers run, and restores all230 entries. All2,300 entry-byte
checks pass, including invalid preparation, actual selected-JMP targets and
reverse restoration. [Arms](../../archive/experiments/rt-live/atomic-branch-data/arms.csv),
[journal](../../archive/experiments/rt-live/atomic-branch-data/journals.csv), [entry bytes](../../archive/experiments/rt-live/atomic-branch-data/entry-bytes.csv).
There are three different second bodies and227 unchanged pairs; both copies
still receive their own real loads.

The native arm has two complete BusyBox output blocks, positive switching29
including two at the full230 cohort, and forced failure26 plus159 partial
bytes. Every complete body equals native; the partial tail gets no completed
work credit. CPU hotplug and existing file/fork/console/signal work continue
through the unchanged cold switch protocol. [Workload](../../archive/experiments/rt-live/atomic-branch-data/workload.csv).
Source storage/layouts and write authority remain in place. The existing
stop-machine publication and retention of old graphs do not prove complete
scheduler-stack drain, physical old-code retirement, source-effect undo or
layout migration. This borrowed L1 image retains its historical2,048-subprogram
cap; this is not pristine upstream256-budget evidence. No kernel, verifier,
JIT, budget or KOperation was changed, and no bytecode was rewritten.

Actual JIT root sizes in the same guest are:

| Function | Before | After | Native | Bytes before → after |
|---|---:|---:|---:|---:|
| sched_domains_mutex_lock |22|17|9|80 →66|
| sched_domains_mutex_unlock |22|17|9|80 →66|
| deactivate_super |54|51|17|174 →164|

Thus the three roots lose13 static instructions and38 bytes:98→85 and334→296B.
[Body deltas](../../archive/experiments/rt-live/atomic-branch-data/body-deltas.csv),
[all before/after/native extents](../../archive/experiments/rt-live/atomic-branch-data/code-counts.csv),
[every decoded instruction](../../archive/experiments/rt-live/atomic-branch-data/instructions.csv). Both mutex
roots lose the five Boolean setup/branch/zero/mask/test instructions identified
in the previous audit. [Exact removed instructions](../../archive/experiments/rt-live/atomic-branch-data/removed-boolean-instructions.csv).
Their remaining comparison and branch test the returned old value directly.
The original lock cmpxchg stays intact. No framework call-path work is added.

Remaining code costs are visible rather than credited as fixed. The two mutex
roots still have eight more static instructions than native: entry/frame work,
register transport, a materialized global address, the explicit comparison
and frame teardown. Their nine-instruction native-member forwarding callees
remain; native uses a slow-path tail jump. deactivate_super still has51 versus
17 instructions, including the existing NULL trap, loop-progress state/helper,
R13 save/restore and two consecutive compare/branch pairs after cmpxchg. The
first candidate branch targets its fallthrough; this is a remaining LLVM/BPF
backend shape, not an extra source atomic or a new compiler guard. Do not
remove source/verification obligations to reach the native count. U/P can
continue from these exact before/after bytes and source graphs.

The dumps contain314 instructions including roots, loaded callees and native
bodies; fourteen aligned native static caller edges have full caller dumps.
[Calls](../../archive/experiments/rt-live/atomic-branch-data/calls.csv), [native callers](../../archive/experiments/rt-live/atomic-branch-data/native-callers.csv).
They are possible call paths, not observed stacks or function hit counts.
Source execution hits, individual source return/state differentials, failed
individual differentials and per-call median/tail costs remain **unmeasured**.
Every cost column stays blank; zero new timing samples or studies were run.
The static reduction does not establish a nanosecond saving or near-native
speed. Activation still adds one direct entry JMP and no per-call manager,
lookup, ticket, counter, lock or atomic; source synchronization stays intact.

The generic receipt collector now distinguishes updated bindings from newly
added names. After the tested switch it retains the actual second
ELF/authority/final-IR triple, removes transient next_object/next_fields
references and preserves all227 unchanged records. The code reader dumps both
loaded generations automatically and uses the selected second ELF for its
read-only operand census. Without this change, the old collector would export
the baseline manifest again when there were no new names. All three retained
objects match the loaded second inputs and differ from their first objects;
all authority bytes match. [Retained versions](../../archive/experiments/rt-live/atomic-branch-data/retained-versions.csv).
All230 current triples remain usable independently of this step's build leaf.

The raw directory retains complete guest outputs, before/after JIT exports,
commands, the frozen C++ include graph, both actual runner sources and exact
three changed old/new triples. It supplies no blanket claim that the other
image functions have been compiled, checked or activated. Independent loaded
graphs keep their existing imports until explicitly relinked; no suspended
frame or data layout is migrated by this code-only switch.

After the feature/CSV push, retired251988012 logical bytes across2857 files: the finished atomic-branch build leaf and superseded descriptor-run verifier/transport bulk. All230 current triples, latest KVM/code, exact changed inputs/controls and open compiler handoffs remain; failed call_cpuidle logs and prior JIT/export dumps are preserved. The four earlier refused candidates were not retried by this optimization run and remain native. Two RT build roots remain for active shared inputs. [Removal inventory](../../archive/experiments/rt-live/atomic-branch-data/retirement.csv).

After the operand-stability successor pushed, its [removal inventory](../../archive/experiments/rt-live/atomic-stability-data/retirement.csv) retires this run's published verifier/transport bulk. Exact JIT/export/code, source/controls and still-referenced triples remain; current full KVM output is retained with the correction.
