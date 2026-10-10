# The same UD2 assembly form represented warnings and terminal BUGs

Instruction spelling alone did not distinguish a recoverable Linux warning from a terminal BUG. Giving every shared trap form a noreturn or infinite-wait meaning changed source behavior and diagnostic effects.

## What happened

An earlier wrong turn is visible on 2026-08-27 in [48a017ed](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293). The retired request packer recognized a matching KOperation descriptor with signature `void()`, qualifier `sideeffect` and template `ud2` as nonreturning. It considered replacing that operation with a verifier-visible `BPF_EXIT` only when the local CFG would still have every instruction reachable; otherwise it kept a returning time-helper placeholder while marking nonreturning native emission in its binding. The patch contains no execution witness. Its instruction-form predicate reads no BUG-table warning flags, so the later warning/BUG finding exposes an omitted source distinction, not a newly invented August guest failure. [Whole control-flow patch](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293).

On 2026-10-02 [f28a2289](https://github.com/eunomia-bpf/ebpfos/commit/f28a2289) scanned all 139 available fixed-set closures. The same UD2 form served WARN and BUG, with `BUGFLAG_WARNING` supplied by callsite flags. The [historical report](https://github.com/eunomia-bpf/ebpfos/blob/f28a2289/experiments/p-planner/bug-flags/summary.md) records 150 recoverable trap calls, 13 terminal traps and nine warning-record constructions; sets overlap. It found that the existing native infinite-wait terminal effect was equivalent to neither source case. That diagnostic changed no bytecode/verifier behavior and ran no new KVM test; raw outputs were `results/p-kop-20261002/bug-flags/`.

[The archived closure frontier](../history/retired-experiments/p-planner/closure-frontier-round12/summary.md), moved on 2026-10-10, reiterates that warning sites resume and cannot share a noreturn proof. This lane did not rerun the old census.

## Root cause

The configured image must have the records before a BUG-table rule can
apply. The 2026-10-10 P probe found canonical `kernel.config` has
`CONFIG_BUG` disabled and its linked ELF has no `__bug_table`. All 382
residual TRAP sites in WK's 252 first-failure originals therefore had no
record to interpret. A candidate reader passed 15 host controls for both
configured layouts, relocated/linked records and malformed inputs, but had
zero applicability and was removed. [Short analysis/CSV](../../experiments/p-asm-files/BATCH.md),
raw `results/p-bug-records-20261010.tar.gz` (`canonical-config.log`,
`canonical-sections.log`, `candidate-sites.csv`, `candidate.patch`).
Paired source IR after removing only diagnostic metadata and the all-120
assembly overlay were unchanged; no new admission or KVM execution followed.
Absence of a record does not establish a recoverable warning or authorize a
replacement exit: the actual invalid-opcode fault context remains unresolved.

Shared instruction form was treated as complete semantics while kernel exception metadata distinguished recovery, terminal behavior and record construction.

The [August CFG predicate](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293) checked instruction reachability under an assumed termination; it did not establish that Linux considered the operation terminal. Inference: a structurally acceptable projected exit could therefore still disagree with the source's warning continuation. The fallback's returning verifier call and nonreturning native emission also described different control flow; a binding record did not prove their equivalence. [Verification/execution distinction](verified-executed-program-divergence.md).

## Options and trade-offs

One terminal lowering is easy and may simplify verifier control flow, but destroys warning continuation and can replace a trap with an unrelated hang. Interpreting the configured section/callsite metadata costs compiler effort and preserves Linux recovery and diagnostics. Leaving unknown forms unresolved is honest until a source-faithful lowering exists. P1/P3/P4 require per-instruction contracts and unchanged admission; prevalence counts do not predict gain when earlier blockers remain, and no runtime cost was measured.

Replacing the August placeholder with an exit addressed a local CFG problem cheaply, while refusing an exit that creates unreachable instructions retained the stock structural requirement. Neither choice answered whether the source warning returns, what it records, or what a real terminal trap does. Faithful LLVM/MC lowering must carry those section-derived effects into the code the stock verifier actually checks; restoring helper placeholders or post-codegen exit substitutions is excluded by [today's compilation design](../design.md). No performance comparison or full-kernel execution followed from that [source patch](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293).

## Decision and rule location

[Design Compilation/P1/P4](../design.md) owns kernel section conventions and source behavior; [AGENTS.md](../../AGENTS.md) excludes semantic shortcuts. Existing compiler metadata interpretation, not a new rule per function, is the required decision.

The historical instruction-form rule and its native projection are retired. Faithful warning continuation, terminal fault behavior and diagnostic effects remain **open** compiler obligations; the October report was a census, not their implemented admission or execution. [Recorded scope](https://github.com/eunomia-bpf/ebpfos/blob/f28a2289/experiments/p-planner/bug-flags/summary.md), [current design](../design.md).

## Notice it early

Decode BUG table flags at each site and test both returning warning paths and actual terminal behavior before assigning noreturn.

Check source recovery and emitted verifier CFG independently: full local reachability under a proposed exit cannot establish the source operation's terminal semantics. Keep the actual operation effects and the later warning path visible. [August predicate](https://github.com/eunomia-bpf/ebpfos/commit/48a017edf82c83af39e3d943032acc2fc4fe9293).
## Related lessons

[exception table types](exception-table-types.md), [exact text assembly](exact-text-assembly.md), [zero gain probes](zero-gain-probes.md), [machine flags and atomicity](machine-flags-and-atomicity.md).
