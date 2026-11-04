# Generic compiler integration and composed code

No timing study was started. The prior checkpoint and machine-path result
were already pushed (`9a9991184`, `20d0a9e63`, cleanup `3c09f0058`). The
question here is generic eligibility and composition in the linked object;
the named pointer-order shape and its path-dependent timings were already
measured in [sched-lock-body-cost](../../../../../archive/experiments/proto/archive/performance/sched-lock-body-cost/README.md).

Raw `results/proto-sched-pointer-order-lowering-20261016-01/` contains the
build/lowering commands, compressed controls, source snapshot, verifier and
serial logs, full JIT/translated BPF, every emitted function's disassembly,
the matching native function and actual entry bytes/journal. Read the
retained derived 22.8 MB component and image in place; no canonical IR, BTF
or image copy, no owned .build tree. [Identities](identities.csv) retain the
actual LLVM18.1.3/RT cohort. It has 137 original bodies, including 42 probe
stubs, 18 support functions and a load driver. It is not WK's newer
233/827 own-admitted scheduler set. No whole-image batch ran.

The rule is in `idioms/parallel_pointer_selects.h`, called by ordinary final
ELF preparation. Two selections must exchange the same pointer values under
the same scalar condition in one block, with available operands. A following
ordinary call consumes one of them and both selected pointers remain live
after it. This recognizes the observed register-pressure problem without
Linux function names. Freeze the condition, branch to two empty blocks,
then merge both pointer values at one join. PHIs preserve the selections'
source type metadata; selection branch weights are not copied onto PHIs.
Original loads, barriers, calls, NULL failure branches and annotated stores
stay in their original order. No native-call contract, field authority,
pointer assumption or loop bound is added. Run this late; scalar cleanup
can otherwise turn the pair back into independent selections.

The retained IR originally contains adjacent selects, but BPF instruction
selection sinks one across a lock call. It then keeps CPU numbers and an
original pointer live through that call. The common branch/join prevents
that duplication. Exactly one pair is recognized across this complete
linked object. [All changes](changes.csv) compare complete instruction bytes,
masking only direct CALL displacements while retaining their resolved target.
154 other component globals match; the cold load driver also differs only
at its relocated map address. The 136 other original bodies are unchanged.

| Form | Functions | BPF slots | Processed verifier instructions | JIT bytes |
|---|---:|---:|---:|---:|
| Baseline with RT's constant quotient lowering |156|3835|18005|24567|
| Plus generic pointer ordering |156|3829|18003|24532|
| Plus existing shared bit-search lowering |143|3531|44344|23214|

All forms retain all 137 original bodies and 372 writer rows. Each passes
normal syscall and non-sleepable replacement loads; the composed object also
passes both real replacement-copy loads, eight complete-object requests in
five KVM guests. The ordinary manager load is separate. Normal checks and
the million-instruction budget are unchanged. We did not modify kernel,
verifier, JIT, bytecode or the runtime's switching protocol.

**Image limitation:** direct disassembly of this retained RT image finds
`cmp $0x800,%rax` at `ffffffff8151c602` in `add_subprog`.
[Limit extract](verifier-limit.csv) records its historical 2048 cap and the
upstream parent's 256. This confirms the [WK finding](../../../../../archive/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md)
for this additional older RT image too. No limit is increased here, but
these loads are not evidence of upstream-limit verification. Their function
counts are below 256; no replay on a coherent 256-cap image was performed.
P/RT must supply that replay before claiming compliant whole-module coverage.

The lock body goes 301→266 bytes, 76→66 static instructions; six spill
store/reload operands and the 24-byte allocated frame disappear. One fewer
callee-saved register is saved. Native is 113 bytes /28 instructions.
[Every resulting instruction](ordered-instruction-origins.csv) partitions
all 66 instructions; [remaining.csv](remaining.csv) accounts for every static
difference with native:

| Origin | Compiled | Native | Extra |
|---|---:|---:|---:|
| Entry prefix |4|2|2|
| Base frame/return |4|4|0|
| Saved registers |6|4|2|
| Arguments and pointer order |8|6|2|
| NULL checks |6|0|6|
| Four per-CPU instruction ABIs |24|4|20|
| Lock addresses |4|2|2|
| Native lock calls |2|2|0|
| Same-queue branch |2|2|0|
| Source field updates |6|2|4|

The per-CPU operation has three operand/scratch moves plus two result-zero
moves around each actual GS INC/DEC. These are emitted by the existing
instruction ABI, not activation locking or a dynamic symbol lookup. The
scratch clobber also explains an extra saved register. BPF emits separate
MOV/ADD for native LEA and load/AND/store for native memory AND. NULL checks
retain their actual safety contract; deleting them without proof is not an
optimization. Stock entry/frame conventions and the current instruction ABI
remain. The two native E8 calls name the same source lock function; no
additional native algorithm call is added. There is no external loop state
in this body. Complete native caller setup and the earlier before-call graph
remain in [sched-machine-path](../../../../../archive/experiments/proto/archive/performance/sched-machine-path/README.md).

The composed object retains prior bit-search results and RT's constant
quotient improvement. Relative to the historical original 24,581-byte JIT,
it removes 1,367 bytes. This is a code-size result on one actual object, not
summed timing savings. Its `cputime_adjust` was already lowered before the
new arithmetic rules, so the full restoring divider is still present; no
claim that RT/P's source-stage wide fixes changed this late body.

RT's existing controller publishes the composed object at its supported 135
entries (93 logic/42 stubs) with one group and rollback journal. Whole-set
switch, rollback, cancel and source BusyBox blocks pass. All 270 native-entry
jumps plus 270 JIT prefixes across two copies match actual exports. Observers
are zero; no per-function hit counts or new differential coverage follow.
There is no new per-call time or proof of the few-nanosecond goal.

Eight eligibility/exclusion controls cover changed conditions, non-swap
pairs, missing calls, dead results, barriers, distinct blocks and poison.
100 host before/after cases compare return values, both stores, call counts
and ordered call payloads for aliased/distinct pointers and both choices.
Repeat lowering is idempotent; native-target IR remains unchanged. These are
compiler controls, not KVM Linux differentials. The first control run failed
because its reporter read stdout while diagnostics use stderr; the transformed
IR was correct. The fixed reporter retains that failed attempt and passes.

A final extraction correction accounts for the controller appending two
372-row writer tables, one per loaded copy (744 raw rows total). The first
extractor incorrectly expected one table; request-specific diagnostics now
supply each load's count and retain both successful-copy receipts. No program,
load, source execution or verifier result was rerun to fix this report.

The cited raw tree was retired after its analysis and extracts were pushed;
[cleanup receipt](cleanup.md) retains its exact path and byte count.
