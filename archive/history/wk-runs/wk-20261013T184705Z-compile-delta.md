# Joined compilation: nine gains, no losses

Raw: `results/wk-20261013T184705Z/`, including `compilation-only.jsonl.gz`,
`compiler-checkpoint.json.gz`, `compile.zip` and `compile-delta-readback/`.
[Named changes and actual codegen exits](wk-20261013T184705Z-compile-delta.csv);
[complete checkpoint, cause ranks and cache CSV](wk-20261013T184705Z.md).

All **20,965 originals +660 auxiliaries** have terminal compilation outcomes:
**18,444 originals +531 auxiliaries compile (18,975 total)**. Versus completed
`140427Z`, original compilation changes **+9: nine gains and zero losses**.
The named gains are the seven callback metadata cases, `msr_init` and
`check_fastcall_stack_contract`. Each current archived codegen log returns 0.
The seven callback producers have the earlier paired U metadata evidence;
`msr_init` routes to SC, and the remaining prior DWARF crash retains WK triage.
No isolated causal commit or admission recovery is assigned to this changed
compiler context.

Original compiler failures rank by normalized cause: unresolved indirect
targets **2,194 (SC)**, BPF stack **45 (U)**, argument ABI **42 (V)**, small
returns **35 (V)**, typed CPU/context storage **27 (U)**, then POP64r lowering
**22 (P)**. The complete checkpoint CSV preserves every cause and the
overlapping source-callee rank; idioms do not split this cause ranking.

The emitted-call screen refuses **1,732 original/auxiliary preparations**
with real uncompiled eBPF calls, six fewer than the prior 1,738. Separately,
source-graph reach finds 13,101 compiled original roots with an uncompiled
callee; its largest blocker is `__const_udelay` (12,981 overlapping roots).
These are different measurement scopes. Neither gives an own-body verifier
rejection, a closure verdict or predicted admission gain. Six workers now
prepare real callee bodies; KVM, closure and BusyBox deltas remain pending.

The checkpoint's draft previously said the joined table had been pushed
while its publication was still queued. The renderer now describes
byte-identical CAS sharing while raw bytes remain available through their
paths, without claiming publication completion. The before/after draft and
unchanged key CSV are retained compressed; reporting controls preserve
counts and publication/retention behavior. Raw data stays available until
its required analysis and extracts are pushed.

The named readback invokes zero compilers and zero KVM guests. It checks the
complete original cohort, matches the checkpoint's exact gain/loss sets and
extracts all nine actual terminal logs. The setup/compile cache clock is
3,317.7 seconds, excluding later preparation, KVM and final publication;
it is not complete incremental latency or an isolated speedup.
