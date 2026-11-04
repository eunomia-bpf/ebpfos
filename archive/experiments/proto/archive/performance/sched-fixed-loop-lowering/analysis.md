# Exact-loop compiler integration without timing

The operator stopped new timing studies. Previous work was already pushed
through `6ad80d22a`. The named [initializer prototype](../sched-initializer-loop-cost/README.md)
already measured four/full expansion; this question is automatic eligibility
and composition in the current object. No new timing or performance ratio is
reported. All counts below are x86 machine instructions, not micro-ops/cycles.

Raw `results/proto-sched-fixed-loop-lowering-20261016-01/` contains commands,
compressed control output, exact source snapshot, verifier/serial logs, JIT
and translated BPF, full body disassembly, matching native image disassembly
and full actual native caller. Only derived component outputs are created;
canonical IR/BTF/images are read in place. Owned .build trees0. The retained
LLVM18.1.3/RT image and 137-original component are the same cohort as the
previous pointer-order result, not WK's newly completed253/827 admissions.
[Identities](identities.csv) preserve the actual inputs. No whole-image run.

The rule extends `FiniteEffectLoops`, leaving its existing full-expansion
mode unchanged. New partial mode accepts an exact single-block/single-latch
loop,16–1024 trips divisible by4, at least one actual store, no nested loop,
no nonduplicatable/convergent calls, and at most32 original IR instructions.
Four copies fit the128-IR-instruction code-size policy. These thresholds
limit compiler code growth, not source execution or verifier work. There is
no guessed bound, runtime remainder, early-exit removal or iteration error.
Explicit source unroll directives, optnone and minsize are respected. LLVM's
normal already-unrolled metadata prevents repeated expansion. Only selected
loops are canonicalized and simplified; unrelated pointer SSA stays intact.

The initial conservative eligibility attempt skipped the target because
Linux compiled it with optsize. The final policy keeps that attribute but
allows the bounded partial expansion, as the existing finite-effect pass
already trades code size for exposed effects. The growth is reported, not
hidden. Source no-unroll still prevents expansion. No function name selects
the optimization. Exactly one loop matches across the linked object:
`init_rt_rq`,100 source iterations. Four original iterations execute in order
for each of25 groups, then all original delimiter/final-field writes execute.

| Composed form | Functions | BPF slots | Processed | JIT bytes |
|---|---:|---:|---:|---:|
| Before |143|3531|44344|23214|
| Grouped initializer |143|3563|43944|23344|

Both pass syscall and non-sleepable replacement load contexts, and both real
loaded copies of the changed object pass: six complete-object requests in
four KVM guests.372 source writer rows and137 originals remain. Every check
and the million-instruction budget are unchanged. The actual retained image
also retains the historical2048-subprogram cap, confirmed in add_subprog at
`ffffffff8151c602`; [verifier-limit.csv](verifier-limit.csv). No limit was
changed, but these are diagnostic L1 results, not upstream256-cap replay.
143 functions being below256 is not a substitute for that replay.

The baseline ELF is byte-for-byte the previous composed object
`888c9205490468bf901f3e2e59c57bb4f93da0eff803a84596b14d28aadc792f`.
The new rule changes one original body; all other136 originals and five
support functions match after direct-call relocation. Only the cold driver
also differs, at its map addresses. [Driver differences](driver-relocations.csv)
retain those differences rather than masking source data/address changes.
Neither initializer has spills or calls. Code grows130 bytes, from202/59
static instructions to332/97. The composed object retains prior bit-search,
constant quotient and pointer-order fixes. Its wide arithmetic was already
lowered; this does not claim to retrofit the earlier source-stage divider fix.

[Every initializer instruction](initializer-instructions.csv) has an origin.
The valid non-NULL path has one backward branch and no interior conditional
branches. The emitted counts are therefore:

* before:16 prefix +19×100 loop +23 suffix =1939 instructions;
* grouped:16 prefix +57×25 groups +23 suffix =1464;
* native:4 prefix +7×100 loop +10 suffix =714.

These are derived path counts, not measured retired-instruction events or
nanoseconds. They assume the ordinary returning initializer path. The NULL
trap stays. Native BTR handles word selection implicitly; BPF's checked
instruction boundary explicitly computes the selected word and low bit.
All200 list-link writes,100 bit clears, delimiter bit100 and final fields
remain. Grouping reduces loop control400→100 and bitmap address/index work
900→525, while adding200 list-address instructions: net475 fewer instructions.
It keeps the existing result clearing after every bit operation (303 XORs
including the delimiter). Source-memory ordering is retained; replacing a
single source bit operation with an interruptible load/AND/store sequence
would need a separate proof and is not done here.

[Remaining work](remaining.csv) accounts for all750 instructions over native:
word/index525, list-address200, ABI clearing300 in the loop, loop-control
saving300 versus native, prefix12 and suffix13 extras. The suffix includes
another three ABI clears, explicit bitmap word projection, separate scalar
field stores/materialization, list address formation and saved-register
restores. Native uses a combined adjacent-field store; source volatile stores
and their checked field authority are retained. Instruction counts do not
assign a latency to any one category or imply the few-nanosecond target.

The actual native caller is `sched_init`; its full157-instruction body and
call are extracted. The unchanged native CALL reaches the entry patch and
checked JIT directly. RT's existing group/journal switches all135 supported
entries together (93 logic/42 probe stubs), runs BusyBox, cancels and rolls
back without error. All270 native jumps and270 JIT prefixes match across both
copies. Observers0 means no new per-function hits or state differentials;
boot-time initialization has already occurred before this publication.

Twelve eligibility controls plus an atomic-operation shape pass. Twelve paired
host effect cases compare full buffers and600 ordered source events per form,
including skipped entry and wraparound values. Three repeated-lowering checks
are idempotent. The existing full-mode regression passes unchanged, covering
volatile/atomic order, unknown/early/large loops and untouched pointer SSA.
These are compiler controls, not new Linux execution differentials.

The earlier accounting source preparation was inspected too. Its update uses
the CPU pointer selected before reading I/O-wait state. Re-selecting the CPU
at a later GS instruction is not justified by this fixture's contracts, so
no such shortcut or synthetic non-preemption assumption was introduced.

WK000746Z completed during publication:253/827 own admissions. The
[latest source row](latest-WK.csv) retains init_rt_rq compiled/own-admitted,
with closure incomplete. This is a named readback, not a replay of that
newer compiler/image or a claim to optimize all253 admitted bodies.

The cited raw tree was retired after pushed analysis and extracts;
[cleanup receipt](cleanup.md) retains the exact path, publication and bytes.

The [complete call-path count](call-path.csv) also retains the shared caller
CALL and the compiled route's native-entry ENDBR plus patched JMP before
its JIT body. Starting at CALL:715 native,1942 baseline compiled,1467 grouped
compiled instructions. Body figures above exclude those two entry-routing
instructions and the shared CALL. Both versions keep the same two-instruction
prefix; caller argument setup is unchanged. These are derived code counts,
not elapsed-time or executed-instruction measurements.
