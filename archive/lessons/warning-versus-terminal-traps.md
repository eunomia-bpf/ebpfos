# The same UD2 assembly form represented warnings and terminal BUGs

Instruction spelling alone did not distinguish a recoverable Linux warning from a terminal BUG. Giving every shared trap form a noreturn or infinite-wait meaning changed source behavior and diagnostic effects.

## What happened

An earlier wrong turn is visible on 2026-08-27 in [48a017ed](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293). The retired request packer recognized a matching KOperation descriptor with signature `void()`, qualifier `sideeffect` and template `ud2` as nonreturning. It considered replacing that operation with a verifier-visible `BPF_EXIT` only when the local CFG would still have every instruction reachable; otherwise it kept a returning time-helper placeholder while marking nonreturning native emission in its binding. The patch contains no execution witness. Its instruction-form predicate reads no BUG-table warning flags, so the later warning/BUG finding exposes an omitted source distinction, not a newly invented August guest failure. [Whole control-flow patch](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293).

On 2026-10-02 [f28a2289](https://github.com/eunomia-bpf/ebpfos/commit/f28a2289) scanned all 139 available fixed-set closures. The same UD2 form served WARN and BUG, with `BUGFLAG_WARNING` supplied by callsite flags. The [historical report](https://github.com/eunomia-bpf/ebpfos/blob/f28a2289/archive/experiments/p-planner/bug-flags/summary.md) records 150 recoverable trap calls, 13 terminal traps and nine warning-record constructions; sets overlap. It found that the existing native infinite-wait terminal effect was equivalent to neither source case. That diagnostic changed no bytecode/verifier behavior and ran no new KVM test; raw outputs were `results/p-kop-20261002/bug-flags/`.

[The archived closure frontier](../history/retired-archive/history/retired-experiments/p-planner/closure-frontier-round12/summary.md), moved on 2026-10-10, reiterates that warning sites resume and cannot share a noreturn proof. This workstream did not rerun the old census.

## Root cause

The separate [configured-image applicability lesson](bug-table-rule-without-configured-records.md)
records the 2026-10-10 probe whose image emitted no BUG records. Its passing
host reader supplied zero applicable sites or admission gain. Missing records
do not establish warning continuation or authorize a replacement exit.

Shared instruction form was treated as complete semantics while kernel exception metadata distinguished recovery, terminal behavior and record construction.

The [August CFG predicate](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293) checked instruction reachability under an assumed termination; it did not establish that Linux considered the operation terminal. Inference: a structurally acceptable projected exit could therefore still disagree with the source's warning continuation. The fallback's returning verifier call and nonreturning native emission also described different control flow; a binding record did not prove their equivalence. [Verification/execution distinction](verified-executed-program-divergence.md).

## Options and trade-offs

One terminal lowering is easy and may simplify verifier control flow, but destroys warning continuation and can replace a trap with an unrelated hang. Interpreting the configured section/callsite metadata costs compiler effort and preserves Linux recovery and diagnostics. Leaving unknown forms unresolved is honest until a source-faithful lowering exists. P1/P3/P4 require per-instruction contracts and unchanged admission; prevalence counts do not predict gain when earlier blockers remain, and no runtime cost was measured.

Replacing the August placeholder with an exit addressed a local CFG problem cheaply, while refusing an exit that creates unreachable instructions retained the stock structural requirement. Neither choice answered whether the source warning returns, what it records, or what a real terminal trap does. Faithful LLVM/MC lowering must carry those section-derived effects into the code the stock verifier actually checks; restoring helper placeholders or post-codegen exit substitutions is excluded by [today's compilation design](../../docs/design.md). No performance comparison or full-kernel execution followed from that [source patch](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293).

## Decision and rule location

[Design Compilation/P1/P4](../../docs/design.md) owns kernel section conventions and source behavior; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes semantic shortcuts. Existing compiler metadata interpretation, not a new rule per function, is the required decision.

The historical instruction-form rule and its native projection are retired. Faithful warning continuation, terminal fault behavior and diagnostic effects remain **open** compiler obligations; the October report was a census, not their implemented admission or execution. [Recorded scope](https://github.com/eunomia-bpf/ebpfos/blob/f28a2289/archive/experiments/p-planner/bug-flags/summary.md), [current design](../../docs/design.md).

## Notice it early

Decode BUG table flags at each site and test both returning warning paths and actual terminal behavior before assigning noreturn.

Check source recovery and emitted verifier CFG independently: full local reachability under a proposed exit cannot establish the source operation's terminal semantics. Keep the actual operation effects and the later warning path visible. [August predicate](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293).
## Related lessons

[exception table types](exception-table-types.md), [configured BUG records](bug-table-rule-without-configured-records.md), [exact text assembly](exact-text-assembly.md), [zero gain probes](zero-gain-probes.md), [machine flags and atomicity](machine-flags-and-atomicity.md).

## Configured terminal UD2 and the L1 terminal protocol, 2026-10-12

The [terminal step/CSV](../../experiments/p-asm-files/terminal-trap-20261012.md)
finds 317 current WK TRAP refusals. Canonical `kernel.config` disables BUG;
scoped `BUG_func` and `repair_env_string` contain naked UD2 followed by an
original LLVM `unreachable`. That source contract permits exact UD2 emission,
without treating returning warnings as terminal or substituting EXIT/PAUSE.
The compiler retains hardware-entry and compiled-handler dependencies.

The first KVM load rejected a CALL-ended no-return proof before processing
instructions: L1 requires its final terminal proof instruction to be
non-branch. The existing scalar marker with KF_NORETURN is the conforming
form; the verifier, resource checks and normal TEST_RUN prohibition stay
unchanged. Six trap and nine dependency test methods pass; sixteen family
pairs include eight actual SIGSEGV deaths per guest. The diagnostic ioctl
entry invokes the stock-loaded program because ordinary test-run returns
EPERM; it is not a compiled hardware-entry implementation. The initial
returning run-context wrapper was removed before execution because fatal
termination cannot run its cleanup. Raw retains that construction correction,
the rejected proof and both guest fault frames. Source/JIT PCs and physical
register allocation differ; compiled exception delivery remains open.
