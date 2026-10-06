# MC assembly CALL ABI (2026-10-06)

## Result

Matching 1,006-function cohort, 106,793 events, source `6531fb1b5`, native
variant `unified-db39f5fc`, LLVM18.1.3/Linux7.1.8:
**791/22/21 → 798/22/21** compiled / stock admitted / composed running.
Change: **+7 compiled, +0 admitted, +0 running**. No function newly passes load.

Both real KVM guests completed with exit0 and no console recovery, under the
shared KVM lock, four vCPUs and 2 GiB. All22 admitted objects are byte-identical
to the control; all22 bind together,21 are exercised,5,165 compiled calls,
zero native fallbacks, identical BusyBox output. Call totals vary with scheduling
(the control had4,410); that difference is not a function-count gain.
Kernel-image SHA256: `f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.

| Newly compiled root | Stock result |
|---|---|
| `__local_bh_enable_ip` | Missing native BTF for `preempt_schedule_thunk` |
| `__queue_work` | Same |
| `d_alloc_parallel` | Same |
| `dput_to_list` | Same |
| `finish_dput` | Same |
| `try_to_wake_up` | Same |
| `alloc_pid` | Allocation kfunc permission denied |

The six CALL roots move from SP-constraint codegen failures to native-BTF
resolution. `alloc_pid` also moves from an LLVM18 `Invalid no_cfi record`
reader failure to compilation; this incidental reader outcome is reported
separately from the six opcode fixes. No previously compiled root regresses.
`sched_balance_softirq` now passes its CALL and stops at caller-held CLI/STI.
`switch_mm_irqs_off` retains its SP constraint failure and belongs to Q.

Raw: `results/p-stack-calls-20261006.tar.gz` (completed run archive).

## Compiler rule

The whole-module MC pass binds the fixed SP input/output by LLVM constraints
and parses the CALL with LLVM's X86 assembler. Assembly `.S` definitions are
outside C LTO, so it also disassembles referenced functions from the matching
native ELF. Symbol/relocation lookup resolves the instruction's real target.
PUSH64r, MOV64rr, CALL64pcrel32, POP64r and RET64 are executed symbolically:
C caller-saved registers are clobbered at the call, every GPR must be restored,
and the temporary stack must balance. Only one nullary void C call is supported.
Unknown instructions, writes, branches, unbalanced restores, call addends,
mutably patched static-call entries and incompatible prototypes remain unsupported.

This proves a C-callable ABI for the **original assembly wrapper**. It does
not remove that wrapper: the callee can observe its return address or frame.
The native differential now checks that distinction; the discarded underlying-callee
candidate was never run in a guest or committed. The final rule preserves the
original target and exactly one effect.

The cut records that target as a normal native dependency. An inferred ABI
allows code production without inventing native BTF or a kfunc ID; the actual
stock load still requires the matching kernel's BTF and registration. The
late lifter runs after U's paired-resource pass. It removes only a closed
read-SP/CALL/write-SP identity. Live numeric SP and joined identities remain
unimplemented. Section directives remain U's responsibility. No legacy paired
preemption rule is removed, and no terminal instructions or verifier limits change.

## Verification

Host diagnostics: 20,000 random native comparisons of two save/restore layouts,
live values, SP, exactly one effect and callee-observed return site. Thirteen
unsupported wrappers remain. Both module-assembly relocations and linked native
ELF displacements are tested, along with absent-BTF cut metadata and BPF codegen.
The existing return-only fixtures remain covered. The MC inventory names CALL
without declaring its native ABI ready when wrapper bytes are unavailable.

LLVM AST scanning selects every cut unit containing the changed annotation,
plus whole-source affected roots and unreadable units: 139 roots. The remaining
867 source units have no changed rule; their exact objects/reports are retained
from the matching frozen control. KOperation data and the native ABI dictionary
are reused verbatim from that same recipe; this landing changes neither producer.


## Residue and attribution

The final late-lifter log records13 lifted `CALL64pcrel32` sites across8 cut
units: six newly compiled roots, `sched_balance_softirq`, and already compiled
`sched_balance_rq`. U's paired-resource pass consumes other annotated CALLs
before P; whole-module annotations are not compilation or execution gains.

| Remaining instruction/convention | Observed sites | Affected roots | Evidence/scope |
|---|---:|---:|---|
| CLI/STI caller-held scope | 2 | 1 | `sched_balance_softirq`, newly exposed; Q/L1 scope contract |
| SP operand (opcode unresolved) | Not measured | 1 | `switch_mm_irqs_off` first codegen failure; not inferred from a register name |
| REP MOVSB with exception/alternative sections | Not recounted | 14 | Control CX first-failure class; U convention handling still required |

These rows describe the measured frontier, not a new whole-tree opcode census.
The complete first-failure table is `composed/composed-outcomes.tsv`; it retains
29 invalid-register/token roots,14 CX-output roots,1 SP-output root, and12
bounds/loop load failures. Source sites for the unchanged867 roots were not
rescanned. The assigned terminal109 cases were already shown to be store/atomic
log endpoints with zero missing-EXIT diagnostics (`TERMINAL-ENDPOINTS.md`).
The new full-cohort log has75 store endpoints and44 atomic endpoints. This
landing grants no writable-field authority and adds no artificial return.

The matching frozen recipe isolates P from concurrent compiler/runtime work.
The final current product splitter/lifter tests also pass, including coexistence
with I's module-assembly-independent runtime-constant lowering (524,288 native
comparisons) and the existing return-only regressions. The next admission work
requires real native BTF/authority for the preserved assembly targets, or a
semantics-preserving instruction implementation; substituting an underlying C
callee would lose its observed frame. Writable resumable state remains dependent
on L1's typed authority and re-entry contract.
