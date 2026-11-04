# Share the atomic's expected value with its branch

**230 functions linked in place together:188 kernel/sched plus42 across11
other source modules; canonical BusyBox membership60/1,012.** The
[13-instruction/38-byte reduction](atomic-branch-analysis.md) remains intact.
This correctness follow-up adds no new function or machine instruction.
[Bindings](../../archive/experiments/rt-live/atomic-stability-data/functions.csv), [modules](../../archive/experiments/rt-live/atomic-stability-data/modules.csv).

Final review found an LLVM edge case in the preceding rule: adding a second
use of an undef-capable expected operand can choose different bits from the
atomic's own use. The retained earlier compiler reproduces this omission in
three structural controls: literal undef, literal poison and an unstable SSA
value. These undefined cases are not executed. [Before/after controls](../../archive/experiments/rt-live/atomic-stability-data/operand-controls.csv).
The existing21,730 defined-input host comparisons did not cover this case;
no source-function failure was observed in KVM.

The generic rule now freezes a nonconstant expected operand once immediately
before the atomic, uses that same value as its compare operand, and shares it
with the branch comparison. An existing freeze is reused. Constants need no
freeze. Defined source values remain unchanged, no memory read or extra atomic
is added, and ordering/volatility/alignment/metadata remain. Literal undef and
poison operands are left unchanged for the existing source audit; this rule
must not hide them. Weak/mixed/value-consumer exclusions remain. Freeze adds
no pointer, lifetime, range or write-authority fact.

All13 structural controls pass through both the standalone and normal product
hooks, with one atomic and idempotent output. The10 defined-input cases still
execute21,730 host return/state pairs with zero differences; the three undefined
controls receive zero execution credit. [Controls](../../archive/experiments/rt-live/atomic-stability-data/checks.csv),
[host scope](../../archive/experiments/rt-live/atomic-stability-data/host-pairs.csv). Rebuilding the final frozen
include graph reproduces the exact compiler binary. The normal product emits
all three real optimized ELFs byte for byte identical to the preceding run;
all authority tables also match. Two final IR files change to retain their
stabilized SSA values; the mutex lock's constant expected value needs no change.
[Actual three-object comparison](../../archive/experiments/rt-live/atomic-stability-data/stable-objects.csv).

Raw: `results/rt-atomic-stability-20261016-01/`. Three fresh owned four-vCPU/2GB
KVM boots replay native Linux separately, positive switching and forced failure.
Both compiled arms freshly load230 pairs, publish/update them in one journal,
keep230 active together and restore230. There are zero load/cold/controller
failures. All2,300 entry-byte checks pass. [Arms](../../archive/experiments/rt-live/atomic-stability-data/arms.csv),
[journals](../../archive/experiments/rt-live/atomic-stability-data/journals.csv), [bytes](../../archive/experiments/rt-live/atomic-stability-data/entry-bytes.csv).
The positive arm has28 complete BusyBox blocks including two at the230 cohort;
forced failure has25 plus219 partial bytes; native has two. Every complete body
equals native; partial output is not a completed block. [Workload](../../archive/experiments/rt-live/atomic-stability-data/workload.csv).
The four previously refused candidates remain native and are not retried.

The collector now includes final IR in its artifact comparison. Otherwise an
ELF-identical source correction would be lost on publication. All230 retained
ELF/authority/IR triples match their selected second inputs, with two source-only
updates. [Retained triples](../../archive/experiments/rt-live/atomic-stability-data/retained-triples.csv). The actual
JIT before/after/native dumps contain240 instructions and twelve aligned static
native caller edges for those two updates; they show no additional code change.
[Extents](../../archive/experiments/rt-live/atomic-stability-data/code-counts.csv), [instructions](../../archive/experiments/rt-live/atomic-stability-data/instructions.csv),
[calls](../../archive/experiments/rt-live/atomic-stability-data/calls.csv), [caller edges](../../archive/experiments/rt-live/atomic-stability-data/native-callers.csv).
The preceding frame/forwarding/guard and32-bit fallthrough-branch costs remain.

Individual function hits, source return/state differentials, failed individual
differentials and median/tail per-call costs remain unmeasured. There are zero
new timing samples. This is a bounded workload/code comparison, not a proof of
arbitrary source callers or near-native speed. Existing direct entry JMPs, cold
binding/version/quiescent policy, retained old graphs and unchanged data layouts
remain. Whole scheduler-stack drain, physical retirement and source-effect undo
are not established. No kernel/JIT/verifier/budget/KOperation or bytecode rewrite;
the borrowed image still has its historical2,048-subprogram cap, not pristine
upstream256-budget evidence. Exact controls, compiler/source graph and changed
triples remain raw for the next compiler/runtime step.

An initial host progress edit stopped before publication because EV had replaced the old RT summary label. The corrected edit preserves EV's committed224-cohort observations and appends only this RT replay; no KVM or timing result belongs to that documentation refusal. Raw doc-update-refusal.json.gz retains the stop.

After the correction/CSV push, removed198610447 logical bytes across2542 files: finished stability scratch and published prior atomic-run verifier/transport bulk. All230 current triples, latest complete KVM/code, exact controls/compiler inputs, prior JIT/export dumps and open failure handoffs remain. Two RT build roots remain for active inputs. [Removal inventory](../../archive/experiments/rt-live/atomic-stability-data/retirement.csv).

After the [254-entry successor](ready254-analysis.md) pushed, its [removal inventory](../../archive/experiments/rt-live/ready254-data/retirement.csv) retires this run's published verifier/transport bulk. Actual JIT/export/code, compiler/controls and referenced source triples remain; latest full KVM output belongs to that successor.
