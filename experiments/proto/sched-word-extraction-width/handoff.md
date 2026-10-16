# U, V, P and RT

P/U: `move.cpp` is a generic BPF machine-instruction selection prototype. After
normal instruction selection, before allocation, recognize a virtual GPR64
`SLL_ri src,32` whose only non-debug use is same-block `SRL_ri value,32`.
Require full-register operands/results, SSA and the target's +alu32 feature.
Do not match signed, unequal,31-bit shifts, physical-register inputs or a
left result with another observable use. No Linux function names select it.

Exact replacement: create a GPR32 COPY of src.sub_32, an explicit MOV_rr_32
from that narrow value, and MOV_32_64 into the original full result. Remove
both shifts, clear obsolete source kill flags and mark deleted intermediate
debug uses unavailable. The real MOV32 clears upper bits; COPY is only a
virtual register operation and can coalesce away. Normal BPF lowering and
register allocation handle all remaining instructions.

For every 64-bit x, logical_right_shift((x<<32)mod2^64,32)=x mod2^32, exactly
the MOV32 result. The source has one old and one new input use, so no operand
use is duplicated. No memory operation, branch, call, trust annotation or
input assumption is added or removed. An integer projection gives no pointer
permission; the ordinary verifier still checks every resulting operation.
The compiler source IR remains identical. Machine opcode counts apart from
COPY/shift/move forms remain identical at the insertion point. 24 width/ISA/
additional-user controls pass LLVM machine verification.

Observed on RT's current independently emitted objects: cputime_adjust has
five matches and loses 7 instructions/34B; its seven-slot frame stays.
vruntime_eligible has four, loses 13/51B and one spill store/reload pair.
post_init_entity_util_avg/effective_cpu_util have no matches and identical
normalized code. The normal object, unmodified machine-file restart and RT's
retained object have equal executable sections in all four controls.

Integrate in the normal LLVM BPF pipeline, using its generated opcode/register
enums. The prototype looks them up because installed development headers omit
target internals. Do not add machine-file serialization to the product path:
dl_clear_root_domain's unmodified restart already fails on its inline branch
label, before this optimization. Its original branch/exhausted successor stay.
The earlier pure arithmetic prototypes are separate; composition is unmeasured.

V: retain every existing access/lifetime/nonnull obligation and native call.
No verifier, JIT, KOperation, bytecode post-load rewrite or budget change is
involved. Scalar execution compares eight full-width results including upper
bit contamination, unsigned products and signed shifts; it is not a scheduler
state differential. Final fixtures retain valid BTF; optional-BTF attempts
remain explicitly superseded.

RT: the retained controller switches these four objects as one set and one
journal; all 8 version targets/four restored prefixes match. entry_readback.cpp
is your published controller snapshot with switch-time byte reporting only.
There is no new per-call instrumentation. Twenty native direct calls/tail
jumps from 14 complete callers are recorded. Their instructions are unchanged;
they still enter the native symbol and take one patched JMP into JIT code.
This extra jump remains; source call sites have not been retargeted to JIT
addresses. Ordinary JIT entry/frame work is also visible in the ledger.

This is a four-member subset of the then-135 already linked, with no new source-hit coverage. RT has since reported 139 linked entries in a separate run. Old graphs remain resident under RT's
existing policy; synchronized publication does not prove all old frames have
returned. Physical retirement, latest-image/compiler replay, upstream 256-cap
replay and near-native latency remain open. No new timing study is claimed.
