# Retain used instruction bindings through image linking

**230 functions linked in place together:188 kernel/sched plus42 across11
other source modules, up six over the retained224.** Canonical BusyBox
membership remains60/1,012. These are checked direct bindings, not230
measured source executions. [Functions and cost columns](../../archive/experiments/rt-live/descriptor-data/functions.csv),
[module counts](../../archive/experiments/rt-live/descriptor-data/modules.csv).

Raw: `results/rt-descriptor-link-20261016-01/`. Three owned four-vCPU/2GB KVM
boots run native Linux separately, normal activation and forced workload
failure. Both compiled arms independently load and bind230, preserve all224
residents, publish the six new ready entries in one arrival journal, update
versions and restore all230. One additional candidate refuses load in both
copies; no cold-link or controller errors occur. All3,644 entry-byte checks
pass, including direct-JMP targets, invalid-prefix preservation and reverse
restoration. [Arms](../../archive/experiments/rt-live/descriptor-data/arms.csv), [journals](../../archive/experiments/rt-live/descriptor-data/journals.csv),
[entry bytes](../../archive/experiments/rt-live/descriptor-data/entry-bytes.csv).

The native arm has two complete BusyBox output blocks. Positive activation
has28, including two at the final230 cohort; forced failure has27 plus320
partial bytes. Every complete body equals native. The partial tail gets no
complete-block credit. [Workload](../../archive/experiments/rt-live/descriptor-data/workload.csv). BusyBox
fork/file/console/signal work, scheduler workers and CPU hotplug continue
through the existing cold switch protocol. Source storage/layouts stay in
place. The existing stop-machine publication and retained old graphs do not
prove whole-scheduler-stack drain, physical retirement, source-effect undo
or layout migration. No whole-image batch, kernel build, new KOperation,
verifier change or budget change was made. The borrowed image retains its
historical2,048-subprogram cap; this is not pristine stock256-budget evidence.

The next scoped work came from ten exact retained WK062409 scheduler units
that previously stopped at `instruction disagrees with source binding`.
The first diagnostic locates default_idle_call's actual current_task producer:
source FUNC38166 correctly names bpf_ebpfos_kop_current_task, but the module
binding table omits it. The scalar recipe binder deliberately excludes this
pointer producer; the typed-symbol binder separately checks the original
current_task allocation and identical return type, then records only the
global's producer metadata. Lowering emits the instruction and can eliminate
the original global, losing the row needed for cross-image linking.

The typed-symbol binder now records that selected descriptor's row too,
without duplicating it on repeated runs. Its existing source-object/type
checks still select the producer; ordinary BTF existence cannot select it.
For older retained units, image-link resolves a missing **used** row through
that instruction's source-image FUNC ID and descriptor namespace. It then
uses the same complete target-prototype, footprint/payload and byte-prefix
checks. It never consults target numeric IDs or environment values to infer
the source symbol. Explicit contradictory rows and ordinary native function
IDs still refuse. This reconstructs identity for an already emitted
instruction; it emits no new operation and grants no pointer provenance.
The normal verifier still checks the resulting program.

A same-current-source/header comparison, differing only in the linker repair,
reproduces all ten original refusals before and advances all ten through
image linking after. Seven emit; six pass fresh native-entry-context loads
and bind together. The earlier frozen-reader diagnostic and one failed host
build with LLVM's default no-exceptions flag remain raw, with no guest credit.
[Exact replay](../../archive/experiments/rt-live/descriptor-data/link-replay.csv),
[57 image-link controls](../../archive/experiments/rt-live/descriptor-data/host-controls.csv),
[18 typed-producer controls](../../archive/experiments/rt-live/descriptor-data/producer-controls.csv). The latter
also checks repeated identical output, layout mismatch, GS widths, original
CPU selection points and template storage. It uses a captured ordinary
assembly plugin, not a replacement verifier or JIT. Source snapshots,
commands, before/after tools, exact units/authority and all seven emitted
objects are retained in the raw archives.

The six new bindings are __x64_sys_sched_getscheduler, bit_wait_timeout,
check_same_owner, sched_domains_mutex_lock, sched_domains_mutex_unlock and
wait_woken. Four candidates stay native:

- call_cpuidle reaches an actual verifier refusal: `STRUCT cpuidle_driver`
  is ambiguous at its first argument. Both copies refuse before binding.
- cpu_idle_poll still needs a supported physical result-register ABI.
- default_idle_call lacks compiled cond_tick_broadcast_enter/exit bodies.
- idle_inject_timer_fn retains emitted_native_contract_argument_0.

[All candidate outcomes](../../archive/experiments/rt-live/descriptor-data/candidates.csv). These are distinct
from failed source differentials. Individual function hit counts, individual
return/state comparisons, failed individual differentials and per-call
median/tail costs remain **unmeasured**. Every cost column is blank; there
are zero new timing samples. Each activation entry still adds one direct
five-byte JMP, with no manager, lookup, ticket, counter, lock or atomic on
the source-call path. Source synchronization remains part of each body.

The actual loaded JIT roots/callees and native functions contain676 decoded
instructions; complete native caller dumps retain nine aligned static
edges. [Extents](../../archive/experiments/rt-live/descriptor-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/descriptor-data/instructions.csv),
[calls](../../archive/experiments/rt-live/descriptor-data/calls.csv), [native callers](../../archive/experiments/rt-live/descriptor-data/native-callers.csv).
Static callers are possible paths, not execution observations. Generated
read/native-member helpers have no original native body; missing symbols
are not credited as zero-cost code.

Both new mutex roots are22 JIT instructions/80B versus native9/44B. The
[26 exact extra static instructions](../../archive/experiments/rt-live/descriptor-data/mutex-extra-instructions.csv)
identify every net addition: four entry/frame instructions, one register
copy, one materialized global address, six success-boolean instructions and
one frame teardown per root. Ordinary strong cmpxchg remains in the final
LLVM IR, with extractvalue index1 feeding a branch. LLVM's BPF lowering
materializes the boolean; the JIT then masks/tests it. Native consumes the
cmpxchg flags directly. Both slow paths also call a nine-instruction compiled
native-member forwarding body; native tail-jumps to the original slowpath.
A call replacing a tail jump changes dynamic slow-path work beyond the net
static count. No mutex path latency or removal is claimed here. U/P handoff:
inspect strong-cmpxchg success-only branch lowering, fixed-register transport,
RIP-relative global opportunities and the existing forwarding frame. Weak
cmpxchg can fail spuriously and cannot use old-value equality as success.
The dump preserves those distinctions instead of treating static counts as
hundreds of measured excess cycles. bit_wait_timeout also repeats the prior
R13 sidecar-only save/restore observation; the existing P handoff remains open.

The linker repair is cold metadata/ID relocation and adds no source-body
instruction. It does not fix these separate compiler/JIT costs. All prior
224 bindings and their loaded-code obligations remain; independently loaded
compiled graphs retain their old imports until explicitly republished.

After the feature/CSV push, retirement removed272001733 logical bytes across3987 files: the finished descriptor build leaf and published224-run verifier/transport bulk. All230 active triples, current KVM/code, exact refused inputs and the open P JIT/export handoff remain. Two RT build roots remain for active images/providers. [Removal inventory](../../archive/experiments/rt-live/descriptor-data/retirement.csv).

After the [paired atomic-branch successor](atomic-branch-analysis.md) pushed, its [removal inventory](../../archive/experiments/rt-live/atomic-branch-data/retirement.csv) retires this run's superseded verifier/transport bulk. Failed call_cpuidle logs, actual JIT/export/code, exact compiler/refusal inputs and still-referenced source triples remain. Latest full KVM output resides with that successor.
