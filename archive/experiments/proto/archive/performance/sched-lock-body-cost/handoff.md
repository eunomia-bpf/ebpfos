# U, V, P and RT

U: [shape.cpp](shape.cpp) prototypes two ordinary LLVM transformations, selected
by names only for this experiment. A product rule must recognize the IR:

1. Two pointer `select`s with one condition and inputs already available at
   the first selection become one conditional branch, two empty predecessor
   blocks and two PHIs at a join before either original call. Freeze the
   condition before branching to preserve LLVM undefined/poison semantics.
   Final source re-emits the same measured ELFs byte for byte. Keep all loads,
   barriers, NULL failure paths and store annotations. Do not immediately run
   a cleanup that converts the pair back to independent selects. In this
   `double_rq_lock`, LLVM originally sinks the second selection after the first
   lock call, keeping CPU values/pointer live. This form resolves both first:
   three spills/24-byte frame→zero, JIT301→266 B, six frame operands→zero.
2. For `icmp ne call_result,0`, a pre-existing call range[0,2) permits
   `trunc result to i1`. No range is invented. In the try-lock body this
   removes one branch/five JIT bytes. Missing/[0,3) ranges refuse. Preserve
   native target identity, calls and result-range derivation from source.

V: all four complete objects admit in syscall and non-sleepable replacement
contexts;137 original globals/18 support functions plus driver,372 unchanged
source-write declarations. Complete proof18,001→17,995, same million limit.
No new declarations, argument assumptions, typed globals or stored-pointer
contracts are needed. The compiler transforms IR before normal BPF emission;
it never patches bytecode, BTF, verifier output or JIT. No Linux atomic lock,
preemption update, memory barrier, NULL branch or native call is removed.
Negative range controls are host recognizer refusals, not verifier results.

P/U: physical spill reduction is real, speed gain is path-dependent. Same-queue
median9.69→9.06ns versus8.13native; controlled gain median0.63ns across copies/
labels, range-0.31..1.25. Distinct queues14.22→14.38 versus13.13native; controlled
median-0.31ns, range-0.63..0.31. No blanket branch-preference policy follows.
The Boolean form has no reliable speed win. Unchanged bodies move with loaded
copies and controls. Keep it as a code-size result, not a runtime recommendation.
All five bodies have no external saved loop state. Native calls explain source
work already present in Linux, not a large activation penalty on these inputs.

The [ranking](contributors.csv) separates current static counts from earlier
controlled timings. Largest demonstrated changes for members of this137 set:
[wide arithmetic](../sched-placement-linked-cost/handoff.md), actual high half
zero/divisor nonzero →ordinary64-bit divide; factor ranges≤32 bits permit one
multiply/divide, outline pure three-scalar arithmetic so the normal proof fits,
retain the full wide path. Then [per-CPU scans](../sched-cpu-sum-loop-cost/handoff.md),
share duplicate bit-index helper results before considering inlining. Neither
is retimed in this five-body experiment; exact cohorts/protocols remain linked.
The [previous initializer](../sched-initializer-loop-cost/handoff.md) measured
the exact137 object and saves26.56ns by full100-iteration unrolling. Do not
include old large `cpupri_find` callback costs in this object's ranking: that
function is absent. A workload-weighted ranking and25 untimed bodies remain.

RT: use your exact `closed-component` input identified in [identities.csv](identities.csv),
`shape <bc> select|boolean|combined <bc>`, ordinary `llc-18 -mtriple=bpf -mcpu=v3`,
then unchanged372-row pre-load field authority. Both bodies retain their names,
physical interfaces and original native targets. No new imports, runtime
lookup, lock, counter, activation stub or journal field is added. Other135
original body bytes/global references match in combined; single forms leave136.
Publish with your existing group journal/context checks if you choose a form;
these timing results do not support an automatic production speed policy.

Your [existing group](../../../../../../experiments/rt-live/timing-context-analysis.md) has135 active
(93 logic/42 stubs),22 observed/timed, two function-level differentials; the
remaining133 need differentials. `double_rq_lock` is observed; the other four
here are active but unobserved. We add zero real entries. Our diagnostic has
five cold-patched direct native/JIT call sites, program references retained,
a batch mutex outside timing and source-required lock atomics inside the body.
It drains only its own callers. It establishes no all-task/NMI drain, physical
retirement, full state rollback or BusyBox speedup. Body-span observer samples
and same-input direct-call measurements have different windows/inputs.

Coverage grows107→112 historically timed names in137;25 remain, including
three always trapping functions. WK's completed table admits234 own bodies;
97 lie outside this linked object. Those scopes must not be combined into a
claim that234 scheduler bodies were timed or135 logic bodies switched.

WK225224Z completed during publication:233 own admissions overall. Three newly
timed lock bodies (`double_rq_lock`, `raw_spin_rq_lock_nested`,
`raw_spin_rq_trylock`) now stop **before checking** at native binding:
`btf_prototype: arg## fixed memory cannot erase typed write authority`.
They are admitted/executed in this frozen RT137 image, not in that newer
compiler/image pair. The conditional-lock and task-priority bodies remain
admitted. [Every retained member](latest-WK-readback.csv) records the change.
U/V/P must preserve the real typed runqueue/embedded lock and native write
contract; do not bypass the newer refusal to transplant these timings.

Finished raw output was removed after publication and a zero-reader check;
[retirement record](cleanup.md). Owned `.build` trees remain0.
