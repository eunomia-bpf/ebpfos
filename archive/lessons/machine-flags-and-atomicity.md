# Instruction values alone did not preserve machine effects

An instruction can return the expected integer while changing carry, overflow, direction flag or atomicity incorrectly. These effects drive later Linux control flow and memory access.

The [November 4 fault-store record and CSV](../archive/experiments/koperation/2026-11-04/analysis.md)
finds five emitted instructions behind descriptors named for one MOV. Inspect
actual emitter bytes before treating an existing descriptor as one operation.
Ordinary MOV stores already have BPF meaning; source exception metadata can
emit zero bytes while retaining the ordinary store and both verifier paths.
When the JIT emits no MAY_GOTO timeout counter, its fault edge must supply no
eventual-exit witness either: stock analysis must still reject unbounded loops.
Sixty-four load controls, sixteen JIT-length pairs and 3,072 normal-execution
native/BPF pairs match. None of these controls induces page-fault dispatch.


The [October 30 native-assembly comparison](../../experiments/p-compiler/c6/analysis.md)
also exposes a test-state trap. Native Clang and the BPF producer both leave
an x87 input on a taken asm-goto edge. Sequential oracle calls in one FPU
context therefore report different final stack positions despite matching
per-invocation effects. Fresh initialized x87/MXCSR contexts for each oracle
repair the comparison; no compiler cleanup change is needed. Native module
disassembly disproves the initial assertion that both exits must pop the input.
Raw failed and corrected runs remain in `results/asm/x87-input-goto-before-kvm/`
and `results/asm/x87-matching-context-kvm/`; observations are in the report's
`register-results.csv`.

The [October18 scalar-store comparison](../archive/experiments/u-imports/store-widths-20261018/analysis.md)
finds the existing source-width repair applied only to argument objects. Native
global stores were still merged across BTF fields; redundant-byte removal also
left missing narrow authority rows. Extend width retention to exact symbol
layouts, and describe other machine widths only inside the same function/type
source byte coverage and valid scalar region. Pointer slots and ordinary BTF
field boundaries remain indivisible. All97 compiled pairs retain equal byte
coverage;100 roots advance5/admit4/lose0,one new name links. Its0 observed
calls and2,048 private-record matches do not prove original execution or a
field lifetime invariant.

The [October 17 qualified retry controls](../archive/experiments/u-imports/qualified-retries-20261017/analysis.md)
find eleven incorrect ordinary-memory recoveries through annotated source
views, explicit debug address spaces and conflicting aliases. A matching
`atomic_t` layout was insufficient. Check every source view before accepting
the ordinary-memory API; do not stop at the first favorable debug record.
The corrected compiler keeps those retry graphs intact, preserves the 34
existing control results, and retains identical code for the actual ordinary
ring-buffer body. Its private-buffer differential matches 1,024 complete
buffers in separate native/BPF KVM guests; forced-fault, suspension and cleanup
semantics remain unproved by that control.

The [October 12 TRAP transport repair and CSV](../../experiments/p-asm-files/trap-record-transport-20261012.md)
finds handler records lost when unit extraction omits `llvm.compiler.used`,
and stale records when optimization removes their trap. Emit the dependency
section with the surviving operation instead of a separately retained global.
Extracted inline/file traps retain both handlers; dead/plain controls retain
neither. Five paired BPF text sections and two original bodies are unchanged;
a fresh bounded KVM load admits the eight-instruction family, with terminal
execution still refused. The raw numeric-ID reader retry is also retained in
`results/p-trap-records-20261012/`; compiled exception entry remains open.

The [October 12 DF extraction repair and CSV](../../experiments/p-asm-files/df-extraction-20261012.md)
found a decoded register wrapper's hidden C prototype absent after unit
extraction. `copy_folio_from_iter_atomic` consequently retained only one of
seventeen clear-DF facts. The conditional summary now belongs to the
translated callee and is copied onto its real declaration; it grants no C
argument ABI and cannot repair set/unknown DF. Removing that attribute
reproduces the lost facts, while both scoped arms still emit 629 instructions.
Three extraction controls, eight source-ABI controls and seven CALL controls
pass; 1,024 fresh native/L1 CALL pairs match. This supplies no original
admission gain. Raw `results/p-df-extraction-20261012/` retains the withdrawn
caller-name draft and the final callee contract.

The [frozen RSP repair and CSV](../../experiments/p-asm-files/frozen-stack-20261012.md)
found Clang's aggregate `freeze` between a proved stack read and its identity
write in `copy_siginfo_to_user`. [LLVM 18's freeze semantics](https://releases.llvm.org/18.1.8/docs/LangRef.html#freeze-instruction)
operate separately on aggregate elements: an already defined RSP field stays
unchanged even when another field is poison. The value/escape proof now
follows that field through freeze, still requiring actual stack-read leaves
and unchanged RSP on every CFG path. Poison/undef stack fields, escaping uses,
arithmetic and stack-changing instructions stay refused in ten host controls.
An identical-source pair changes named-register failure to 58 emitted
instructions; 1,024 native/L1 CALL pairs match. Original admission awaits WK.
Raw `results/p-frozen-stack-20261012/` retains the real input and closed graph.

## What happened

The [RT operand-stability follow-up/CSVs](../../experiments/rt-live/atomic-stability-analysis.md)
corrects that strong-atomic rule's missing LLVM undef case: a second use of an
undef-capable expected value may choose different bits. Share one freeze at
the atomic, and leave literal undef/poison operands for the source audit.
Thirteen structural controls retain weak/value-use exclusions;21,730 defined
host pairs match. The three real optimized ELF/authority pairs remain byte
identical and fresh230-entry KVM switch/rollback passes. Undefined fixtures
receive no execution credit. The collector must retain corrected final IR even
when executable bytes are identical; two such source-only updates now survive.


The [October16 RT strong-atomic branch step/CSVs](../../experiments/rt-live/atomic-branch-analysis.md)
removes intermediate success-Boolean materialization without changing the
atomic operation. Only strong32/64-bit cmpxchg with branch-only success uses
can compare its returned old value to the expected operand. Weak operations
can fail spuriously and stay unchanged, as do mixed/value consumers. Ordering,
volatility, alignment and metadata remain; ten controls/21,730 bounded host
return/state pairs match. All230 entries load and switch in KVM, with three
smaller bodies, full rollback and matching complete native BusyBox output.
Loaded JITs lose13 instructions, not a measured number of nanoseconds; actual
source hits and per-function differentials remain unmeasured. A32-bit backend
fallthrough compare/branch and existing forwarding/guard costs remain visible.


The 2026-10-10 random-instruction work has separate records for [independent hardware observations](random-instruction-differential.md) and [zero failure-path coverage](random-failure-unobserved.md). Its MC rules bind data and carry, retain condition outputs and stock memory bounds, and keep matched-image compilation distinct from admission.

The 2026-10-10 XArray failures have separate records:
[unlocked old-bit results](unlocked-bit-carry-contract.md) and
[the stale catalog-count assertion](catalog-header-count-assumption.md).

The [P planner archive](../history/2026-10-10-p-planner-rounds.md) records defined bit scans, CMPXCHG, XADD old-value outputs and bit-string addressing in 2026-10-03–06. The [inline-assembly archive](../history/2026-10-10-p-inline-asm-rounds.md) records later signed SUB/CMP predicates, caller DF preservation across C memory intrinsics, and unlocked XADD/CMPXCHG at their actual addresses. It distinguishes 1,024-case KVM family differentials from unchanged or pending full-image gains.

The 2026-10-10 findings have separate files: [initialized array atomic spans](initialized-array-atomic-span.md) and [padding-control target layout](padding-control-target-layout.md).

On 2026-10-03, [c8bd1c71](https://github.com/eunomia-bpf/ebpfos/commit/c8bd1c71) records a 64-bit `*ri8` lifting bug surviving a differential corpus restricted to 32-bit registers and immediates. Extending the host corpus to all 39 claimed forms covered 64-bit SUB/OR/XOR, negative immediates and `bsfq`; 100,000 inputs per form then matched the native oracle. This is a repaired instruction-width defect and a coverage lesson, not 39 stock admissions or a KVM execution claim. Test accepted operand forms and immediate sign extension, rather than one representative mnemonic alone.

The [September 8 source-atomic record](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6/results/llvm-source-atomic-execution-20260908-v78/README.md) used wrapping i32 add/sub without no-wrap flags, tested zero on the wrapped result and sign on bit 31, and retained identical operands and alignment. Four-vCPU KVM exercised fourteen operations, including 0x7fffffff+1: 125 verifier instructions processed, 383 JIT bytes, return 1 and map words 9/7. Actual lowering covered 41 operations in 23 functions while 49 of 90 candidate calls remained opaque because alignment was unproved. The [per-CPU record](https://github.com/eunomia-bpf/ebpfos/blob/1f9912e0/results/canonical-percpu-rmw-boundaries-20260908/review.md) replaced time-helper projections with 264 real inc/dec effects and executed eight 32/64-bit boundary cases, checking neighboring words and all untouched bytes. These sequential diagnostic operations establish neither concurrent ownership nor faithful general unlocked-RMW behavior; their full compiler still rejected current_task’s loaded scalar. Preserving return/flag/width/effects is separate from granting pointer authority or proving SMP ordering.

The complete [September 8 C++ atomic lowering](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tools/component-gen/atomic_pointer_lowering.inc) specifies how the narrow condition is preserved: a volatile sequentially consistent i32 `atomicrmw` returns the **old** word, then ordinary wrapping i32 add/sub reconstructs the new word used by the condition. Zero uses equality with zero; sign uses `icmp slt i32` against zero and is extended to the source i8 result. No signed no-wrap promise is added. `add32`/`sub32` have no source return; the zero/sign forms retain their separate returned observation. Reading the stored word again would permit an intervening writer to change the condition's subject, whereas computing from this RMW's old value ties the flag to the same update. That last comparison is an inferred concurrency reason for the implementation, not a recorded contended execution.

The whole [host fixture](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tests/atomic-source-lowering/test_atomic_source.py) compiles the transformed LLVM into a native shared library and checks all four modes over six input pairs. In its sign cases, `0 + 0xffffffff` gives a negative wrapped word, while `0x80000000 + 0x80000000` wraps to zero and gives sign false. The expected-value assertions model wrapped bits; this is not a separately compiled native-assembly differential. The same fixture removes the alignment fact and expects zero of four calls to lower. It also changes the descriptor's sign output (`@ccs`) to overflow (`@cco`) **and recomputes the constraint digest**; the other three modes lower while that call remains. A valid digest thus does not establish that a different condition output has the supported semantics. [Exact descriptor matcher](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tools/component-gen/atomic_source_lowering.py).

The [generated guest input and transformed IR](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/results/llvm-source-atomic-execution-20260908-v78/transformed.ll) retain nine added 32-bit calls plus the five earlier atomic calls. The [guest consumer](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tests/atomic-source-lowering/guest.c) runs one finite sequential `BPF_PROG_TEST_RUN` on an ARRAY-map value, checks return 1, final 64-bit words 9/7 and all remaining words unchanged. Four online CPUs in the [complete serial stream](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/results/llvm-source-atomic-execution-20260908-v78/stdout.txt) describe the VM, not four simultaneous atomic workers. The serial identifies modified Linux `7.1.8+` with the historical native runtime. The [identity file](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/results/llvm-source-atomic-execution-20260908-v78/identity.txt) records operation, consumer, image and configuration hashes, without a kernel revision. Reported 125 processed instructions are verifier work, and 383 bytes are JIT output; neither is a throughput comparison or admission of the 23 affected real functions.

On 2026-10-10 LLVM MC marked port IO as having unmodeled effects. The DF analysis consequently lost a clear DF after scalar OUT, retaining all six later INS/OUTS sites in the first host build. The opcode rule now preserves the incoming DF fact across IN/OUT and INS/OUTS; it supplies no missing instruction descriptor and cannot turn set/unknown DF into clear. Host controls exercise both distinctions. The six instruction operations use fixed-width typed memory proofs, while REP and source index/count updates are compiled IR. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-string-ports-20261010.tar.gz`: `direction-before/`, final host tests, 1,024 matching KVM pairs and the rejected four-byte INSL access to a one-byte stack buffer. Original-kernel admission gain remains zero.

The separate [opcode-only cluster lesson](opcode-only-clusters-lost-lock-prefix.md) records the 2026-10-10 `db2806d9` applicability error: all nineteen XOR first failures were locked, so the passing unlocked fixture reached none. Prefix-aware diagnostics preserve the actual atomic storage/result obligation without changing code generation. [Analysis and CSV](../../experiments/p-asm-files/BATCH.md).

## Root cause

On 2026-10-10 extracted fastcc callee declarations dropped their C debug
calling-convention evidence. The source DF analysis consequently forgot an
already-clear flag after ordinary C calls. Recording that proved source ABI
before extraction restores one site in four of eight queried Linux bodies;
unknown/set DF, naked entries and register conventions still refuse. The four
scoped backend checks remain blocked by actual register-ABI targets/CPU storage.
[Analysis/CSV](../../experiments/p-asm-files/BATCH.md), raw
`results/p-source-df-20261010.tar.gz`, retain matched readers, the before/after
queries, eight extraction controls, 43 DF controls and 1,024 separate KVM CALL
family matches. The existing empty-discard-section test had a stale refusal
expectation: decoded executable bytes contain no DF-changing instruction.
Its failed expectation and corrected positive control are retained. No original
body executes and no image admission gain is attributed to this repair.

Inference: modeling only the destination register missed architectural state that subsequent source instructions observe. LOCK and unlocked forms also have different concurrency guarantees.

## Options and trade-offs

Value-only rules are cheap but not Linux-equivalent. Over-strengthening every memory RMW to an atomic can add cost and obscure context guarantees. Complete register/flags/address semantics plus exact supported KOperations takes more effort and fits P1/P4. Stock acceptance is necessary but does not prove SMP ordering; family differentials need flags and neighboring bytes, with separate concurrency controls.

For these supported locked 32-bit forms, reconstructing only the observed zero/sign result from the atomic's old word preserves the narrow value and observation with ordinary IR plus the real atomic operation. Widening before testing or assuming signed no-overflow can change the source condition; replacing an unsupported overflow-output form with a sign-output rule would lose another observation. Keeping unsupported calls in the closure costs further lifting/admission work. The source matcher and minimum four-byte alignment are compiler preconditions, not proofs of ownership or successful allocation. No performance cost of this reconstruction was measured. Today [Compilation/P1–P4](../../docs/design.md) places exact instruction recognition in the C++ LLVM/MC lifter; the retired Python descriptor generator is not a product requirement. [Source rule and retained boundary tests](https://github.com/eunomia-bpf/ebpfos/commit/b15b57c6c66c6010f04bbc8aac7b06665c52b823).

For the extracted-declaration recurrence, preserving a proved source C DF
contract before debug scopes disappear costs one compiler attribute and shared
C++ recognition. Treating every LLVM fastcc declaration as ordinary C would
invent entry state; retaining no fact would keep the four avoidable lifting
barriers. [The selected patch](https://github.com/eunomia-bpf/ebpfos/commit/d30b6265545e281a02a132792e5330dd6a179c2e)
excludes naked and register-ABI functions and does not clear unknown/set DF.
It proves neither physical argument registers nor memory permission. The
1,024 CALL-family matches exercise a representative, while the four original
Linux units still stop before stock loading; the leading `_copy_from_user`
hub still needs STAC/user-access context. No stock gain or speed measurement
belongs to this metadata repair. [Source DF results and CSV](../../experiments/p-asm-files/BATCH.md).

## Decision and rule location

[Design P1/P4](../../docs/design.md) requires per-instruction semantics and original ordering. [Per-CPU idiom](../history/idioms/per-cpu-pointers.md) preserves width, volatility and atomicity.

## Notice it early

List all read/written registers, flags and bytes, plus atomic/context requirements. Test failure paths, overflow and packed or unaligned operands. Include cases where the sign flag and overflow flag differ, and verify that a refused descriptor leaves its source call present. Count actual concurrent callers separately from VM vCPUs. The [retained tests and guest](https://github.com/eunomia-bpf/ebpfos/blob/b15b57c6c66c6010f04bbc8aac7b06665c52b823/tests/atomic-source-lowering/test_atomic_source.py) supply expected-value and refusal evidence; concurrent flag/result validation remains an unexecuted extension of this historical fixture.

## Related lessons

The 2026-10-12 [protected-CALL controls/CSV](../../experiments/p-asm-files/protected-call-20261012.md)
expose a runtime effect beyond registers: ordinary MAY_GOTO carries a timed
escape when it participates in a loop. A zero-byte exception annotation must
not borrow that termination guarantee. A forward fault edge can still cycle
through a backward recovery JA. The annotation now rejects nonzero SCCs from
the stock CFG analysis; ordinary MAY_GOTO keeps its timed machinery. Raw:
`results/p-protected-call-20261012/load-controls-scc/`. Both cycle controls
are load-only; no fault or infinite native loop is executed.

[llvm fence](llvm-fence.md), [execution context](../../docs/dev/lessons/execution-context.md), [assembly stack and vectors](assembly-stack-and-vectors.md).


## Core atomic-OR retries, 2026-10-11

The [atomic-OR retry prototype](../experiments/proto/atomic-or-retry-collapse/analysis.md)
recurs on preserving the atomic operation's returned observation.
Two saved WK bodies implement an OR through a volatile read and a
compare-exchange retry. A C++ diagnostic recognizes their identical
three-block shape and emits one volatile system-scope seq_cst atomic OR,
retaining the initial volatile read, entry compiler barriers and winning
old-word result. Canonical stock KVM admits both independent globals:
`irq_work_claim` falls 26 to 8 BPF slots and `ring_buffer_record_off` 21 to 4.
The originals reject for 8,193 pending jumps and an infinite loop respectively.
Raw: `results/proto-atomic-or-retry-collapse-20261011/`.

Only the existing test-run-enabled L1 image executes the comparison: 8,192
sequential native/JIT inputs and 64 shared-word concurrent rounds match,
including source return values and all neighboring bytes. Each IRQ round
has one successful claimant among four pinned CPUs. This is aggregate finite
concurrency evidence, not a publication-ordering proof or paired per-call
linearization trace. Native uses the unchanged saved source CAS loop.
Checking the newly stored pending bit instead of the atomic operation's old
word would change 2,048 recorded sequential answers, even with correct final
memory. Record-off does not use the old word; its emitted BPF OR is
non-fetching, while IRQ uses fetching OR. The stock verifier decodes both
although LLVM 18 objdump spells some of those encodings `<unknown>`.

The useful compiler choice is to recover a supported ordinary-memory atomic
operation when the source shape and complete effects justify it. Not every
CAS loop is such an operation: conditional exits, retry work, widths,
ordering and returned observations remain obligations. This prototype does
not prove a general recognizer or authorize MMIO substitution, a loop cap,
new verifier semantics or product adoption. Its global checks use WK's fixed
writable memory-extent ABI; typed kernel-object lifetime and whole-image gain
are separate. The compiler and U own integration under Design P1/P3/P4.

## Conditional inode retries are not atomic add, 2026-10-11

The [inode-version retry prototype](../experiments/proto/archive/loops/inode-version-retry-steps/analysis.md)
tests the contrasting `inode_maybe_inc_iversion` shape. A failed CAS updates
its expected word; the next source decision can return false when that word
has lost the queried bit. The initial no-query path has one full barrier and
re-read, and a successful update clears the flag while adding two.

Native KVM compares source-style and phase readers on identical staged
private-inode writes: all 1,152 answers, final words and complete instrumented
event arrays match. In 72 cases a failed CAS leads to false. A prechecked
atomic add instead gives the wrong answer in those 72 cases and differs in
answer or memory in 744 overall. Resetting expected before every retry differs
in 684 cases, including 612 diagnostic watchdog expirations. The watchdog is
not a source exit. The 16-byte scalar cursor excludes the original inode and
immutable force argument retained by the harness. Linux's exported function
also matches all separate stable-input controls, not the staged mutations.

The unchanged canonical stock verifier rejects a small unbounded scalar CAS
fixture after 196 processed instructions; a one-phase fixture admits at 67
BPF slots and 76 processed instructions. This is fixed private-map admission,
not transformation/admission of the saved WK inode body or BPF execution.
The BPF fixture's compiler barrier does not supply the source's full SMP
barrier; the native test executes that barrier. Raw:
`results/proto-inode-version-retry-steps-20261011/`, with adjacent prototype
CSV extracts. There is no concurrent writer, ordering or general continuation
proof. Preserving expected value, phase, original arguments, legal context
and full ordering remains the compiler/runtime obligation under Design P4/P7.

## Product retry effects, 2026-10-11

[U's product rule and CSVs](../archive/experiments/u-imports/atomic-retry-20261011.md)
retain two independent global reject→admit controls and separate original-Linux
versus L1 execution: 8,192 sequential pairs and 64 four-CPU rounds match.
The prototype whitelist would accept and discard an additional volatile load
in its retry block. The product's 25 host controls instead refuse extra loads,
stores, calls, fences, nonempty assembly and escaping success values. It also
requires the actual source `atomic_t` debug object and matching physical word:
volatile LLVM memory alone does not distinguish ordinary atomic memory from
MMIO (Linux `Documentation/atomic_t.txt` explicitly excludes MMIO). This source
domain fact grants no pointer origin, bounds or permission. The initial read,
entry barriers and winning old word remain; failed retry-only compiler barriers
vanish with the recovered operation. Raw: `results/u-atomic-retry-20261011/`.
Finite comparisons do not establish general ordering or whole-image gain.

## Register inputs through CPU selection, 2026-10-11

[U's GS-store control and CSVs](../archive/experiments/u-imports/percpu-register-stores-20261011.md)
retain 6 admissions/12 refusals and 1,024 complete native/BPF record matches.
Stock `this_cpu_ptr` overwrites r1-r5: retaining a value for the store needs
r6 in the proof, the same native register result, and an explicit LLVM r6
clobber. The existing x86 `detect_reg_usage` also scans descriptor proofs,
so the JIT preserves this callee-saved register across global calls; merely
assuming an inline-asm clobber reaches JIT bytecode would be insufficient.
Width JITs retain one GS memory MOV plus register-only scratch/return MOVs;
flags are preserved. The initial independent source global also rejected its
unchecked nullable input; an explicit check in the diagnostic source repairs
that rejection. Neither a callee's field authority nor a caller's valid test
input grants the independently checked global a non-null argument. No compiler
check, lifetime promotion or annotation was introduced. Raw:
`results/u-percpu-register-stores-20261011/`. WK credit remains pending.

The [narrow GS XADD control/CSV](../archive/experiments/u-imports/narrow-gs-xadd-20261012.md)
checks another register-width obligation: byte and halfword XADD replace only
AL/AX, while the proof's memory load zero-extends the returned old value.
MOVZX after the single GS instruction clears the remaining result bits and
preserves XADD's flags; LEA retains the full input-plus-old scratch sum.
Four-CPU, separate-native execution compares 4,096 direct descriptor cases,
including inputs with high bits set, alongside the same-source compiler
differential. Checking only the source's truncated result would miss a bad
full-width descriptor return. Neighboring fields and the declared scratch
clobber remain part of the comparison; no concurrent-writer or interrupt
stress proof is claimed.

## One-instruction GS arithmetic, 2026-10-11

The [GS arithmetic control/CSVs](../archive/experiments/u-imports/percpu-arithmetic-20261011.md)
keep INC/DEC/ADD/SUB as their original 32/64-bit GS opcode. Rewriting INC/DEC
as ADD/SUB changes carry; selecting a CPU and then doing a separate memory
update adds a migration window. MOV bookkeeping preserves flags, the proof
and native code both clear r3, and r6 holds the actual source input. ZF/SF
come from the new value at the source width. Literal MC immediates and `re`
constraints must both be decoded; a 64-bit value outside signed imm32 uses
the permitted register alternative. The first compiler attempt left literal
SUB unresolved; that diagnostic remains in the compressed raw.

All 34 unique KVM controls pass (24 forms/flags, ten required refusals).
The representative source's 1,024 records include 128 set ZF results and
476 set SF results, matching a separate native Linux guest and all neighbor
bytes. Two canonical accounting globals admit without execution. This finite,
CPU-pinned instruction-family comparison is not concurrent-writer evidence
or a proof of whole-image admission, migration exclusions or runtime speed.

The [logical extension and CSVs](../archive/experiments/u-imports/percpu-logical-20261011.md)
retain 60 valid forms/17 refusals and 1,024 separate-native matches. MC names
full narrow immediates `AND8mi`/`AND16mi`, whereas 64-bit forms use `mi32`;
assuming the latter suffix left two literal controls and a core OR16 unresolved.
Decoded `%b`/`%w` register slices may come from wider scalar inputs. Narrow
proofs must truncate before ZF/SF, and byte native emission needs REX to select
SIL rather than DH. The final 37 host diagnostics cover the observed omissions;
the finite native comparison retains the scope above.

## Locked narrow XOR recurrence, 2026-10-11

[P's locked-XOR analysis and CSVs](../../experiments/p-asm-files/locked-xor-20261011.md)
retain 1,024 separate-native/eBPF KVM matches and 27 memory/context controls.
A void-only candidate passed its initial host controls but did not bind the
original `folio_unlock` SF output; source inspection caught this before guest
publication. The family then exposed literal immediates with no scalar input
constraint: MC must supply their value. SF and inverted SF now come from the
same locked instruction, avoiding a racing reload; proof and native scratch
results agree. The initial code-generation failure remains in
`results/p-locked-xor-20261011/family/`; final execution and corrected runner
metadata are in `family-published/`. Fifteen of twenty selected original bodies
compile; this is no contention proof or whole-image admission measurement.

The [user-window step/CSV](../../experiments/p-asm-files/user-window-20261011.md)
first calculated AC masks/XORs inside the test routine. After lowering,
LLVM moved shifts between CLAC and the subsequent PUSHF: 802/1,024 pairs
differed despite matching AC and data. Retain raw volatile flags snapshots
and compare transitions outside the tested routine. The failed family is
preserved under `results/p-user-window-20261011/family-repaired/`; the later
run alone supplies the reported differential verdict. Initial physical flags
may differ between native and BPF guests; no equal-entry-flags claim follows.

## REP count-conversion glue, 2026-10-12

The [REP repair/CSV](../../experiments/p-asm-files/rep-flags-20261012.md)
finds that the descriptor’s byte-to-qword SHR changed flags before its
flag-preserving MOVSQ. The old family’s logical flag outputs did not expose
physical ABI glue. A static native-guest encoding control records 1,024 old
flag mismatches despite correct data/progress; internal PUSHFQ/POPFQ reduces
that to zero. The existing separate native/eBPF family still matches all
1,024 cases and rejects both short extents/null. Raw:
`results/p-rep-flags-20261012/`, retained compressed. Actual faults/MCE and
kernel-context physical flags are not measured by the encoding control.
Test observable state at the emitted instruction boundary as well as lifted
IR results; preserve the current flags internally, never restore supplied
flag bits. No verifier rule or bounds requirement changed.

## GS comparison failure still requires a store, 2026-10-12

The [scalar GS comparison rule/CSV](../archive/experiments/u-imports/gs-compare-20261012.md)
checks a destination store on both CMPXCHG outcomes. A proof that checks only
the successful update would incorrectly permit a failed comparison on a
read-only destination or without writer authority; x86 writes the old word
back on failure. Both scalar inputs must survive stock CPU selection, and
the native emitter must establish the same two retained scratch words and
three cleared words as the proof. LLVM declares both scratch clobbers.
Forty KVM admission controls pass; missing authority on failure rejects.
The separate-native differential matches 4,096 complete register/memory
records, including narrow upper bits, plus 1,024 compiled-source records.
This is bounded private-storage evidence, not interrupt contention or retry
termination proof. Clang already expresses boolean flag-output assumptions;
host checks compare their count before/after lowering instead of prohibiting
an existing source fact.

The October17 RT [shared-mm exact-address experiment](../../experiments/rt-live/shared-mm/conflict-analysis.md) finds the same semantic distinction at a scalar native boundary: a pure, total hint transformation can still change MAP_FIXED_NOREPLACE alignment/collision behavior. The older fixture applied the transformation to its oracle and expected this changed domain. Use the original native argument for exact-address controls and exercise two versions claiming one interval;11 old failed rows become936 passing final KVM observations after preserving both fixed flags. Widening an existing AND mask adds no BPF/JIT instruction;it does not prove general cross-version invariants.

The October29 native MMIO width [repair and KVM controls](../../experiments/p-compiler/c5-word-memory/analysis.md) retain the source alignment of one while preserving a word access as one instruction. Four byte stores are not a device-equivalent replacement for one 32-bit store. Declare the native target's actual unaligned scalar operations legal instead of inventing alignment. The old focused image times out before workloads; the repaired image matches separate native outputs. This is bounded functional evidence, not a proof of every device operation.


## Single-opcode REP ABI and post-effect faults, 2026-11-04

The [KOPS REP record](../archive/experiments/koperation/2026-11-04/analysis.md)
replaces the earlier count-conversion wrapper with one REP opcode. Preserving
flags inside a seven-instruction wrapper fixed that symptom but did not meet
the design. Bind RDI/RSI/RCX directly to BPF r1/r2/r4, move footprint arithmetic
into the checked proof, and expose actual remaining count on both paths.
A pre-effect edge loses partial progress; a post-effect edge must describe
post-proof state and reuse the single exception entry without a runtime test.
The 1,620-case kernel guard diagnostic includes 1,080 faults with zero
native/JIT differences. It bypasses verification for invalid operands;
112 load controls establish the separate admission/refusal evidence.
Neither test injects machine checks.

On 2026-11-15, the KOperation return-log comparison exposed a second evidence
boundary: verifier state pruning proves safety without printing every path's
EXIT. The union of expanded scalar return states can omit an actual result
from a safely pruned suffix. The existing reader now marks those logs
unsupported for return containment or exclusion; it does not reconstruct a
second ordinary-code verifier. Reanalysis still detects the retained real
CMPXCHG32 high-half bug and accepts its repair. The original observations,
corrected rows and limits are in the
[KOperation analysis](../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md).
Native/JIT agreement and return-state enumeration remain distinct evidence.


## 2026-11-16: kprog entry point and comparison relation

Source 740's KOPS jobs initially used upstream `encode()` as if it were the
complete renderer. That primitive rejects UD2, while `append_branch_or_ret()`
emits its architectural invalid-opcode fault. The full 755 inventory corrects
the inference for all actual records; the earlier parser-refusal output is
retained and explicitly superseded. A low-level encoder result is not a
complete-tool or verifier verdict.

The MOV-GS control in real KVM agrees at zero segment base and diverges at a
nonzero base; returned GPR values therefore need the segment input in the
relation. The initial scalar LEA comparison also diverges for PC-address
forms. The complete renderer emits a logical CODE token, and 765 relates it
to the actual CPU next-instruction address without rewriting observations or
native bytes: 64 relations agree. This repairs the comparison's meaning,
not an established instruction defect. The local-allocation controls remain
scoped to those allocations, and BTF-generated CALL prototypes do not prove
an assembly thunk's register-preserving ABI or effects. All published
whole-definition proof dispositions remain trusted.

Evidence and both failed/corrected raw paths: [KOPS Source 740 report](../../experiments/verifier/2026-11-08-raise-verified/kops/analysis.md).


The full proof-link recurrence also matters: native-link removes pure-NOP
entries to zero bytes, while its stack-range analysis indexed the first
instruction. KOPS 778 applies the tracked empty-stream analysis patch and
repairs only 884 recorded errors, reusing 11,979 successes. The subsequent
actual KVM model load still refuses the external private entry ISA before
analysis. Separately, a pure-NOP model receipt cannot be assigned to a
compound record merely because both contain NOP: KOPS 781 associates every
model with its actual compiled-ID/record-offset owners. All proof labels
remain trusted and the six measurement definitions stay unchanged. See the
same Source 740 report and its repaired verdict tables.


The Source 740 LEA follow-up separates address computation from memory
capability. The actual 3,389 bug-table targets are writable and contain code
and string relocations; their identity is not a readonly zero array. Two
universal canonical decoder/materialized-handler/frame theorems now cover
all actual RIP64 and self-disp8 LEA steps, while object rights and compound
record composition remain explicit. Real KVM observations cover 5,632 bounded
states, including flags, modeled XMM0 and private stack. RSP uses the existing
entry-base coordinate, and DF is captured before the observer restores its
host C ABI. Neither the finite observations nor an address-only theorem
establishs full object authority, all vector state or interrupt/concurrency
behavior. Exact theorem axioms and actual-byte premise tables are retained in
the same KOPS report; every whole-definition proof label remains trusted.

The Source 740 UD2 follow-up records exception delivery separately from the
faulting instruction and from Linux report/return behavior. Real KVM captures
32 user SIGILL frames with unchanged fault PC, vector six, zero error and an
RF bit added by delivery; fixture recovery happens after capture. Comparing
unpopulated observer-only register slots initially produced false differences;
the corrected observer compares all sixteen actual GPRs plus flags, modeled
XMM0 and private stack. Universal conditional flag/PC algebra keeps an arbitrary
returned report state, without assuming a callback returns or preserves the
pre-fault state. All actual bug tables are writable; 2,661 initial once-warning
sites can write DONE. Static WARNING metadata alone proves neither kernel
return nor terminal behavior, and ELF mutability is not a runtime capability.
The existing KOPS Source 740 report retains exact successful theorem axioms,
actual PC32 binding premises, failed attempts and hardware scope; all labels
remain trusted.

The scalar-entry follow-up gets a NOP proof model past the private input ISA
without replacing an unknown result with a constant. A proof-only raw-socket
prelude joins two fresh normal-helper u32 abstractions; universal word/list
reconstruction checks, while concrete PRNG surjectivity and native entry,
helper-effect and compiled correspondence remain unproved. Real KVM loads
all 42 affected distinct models: ten accepted, 32 refused, every row retained.
The first batch exposed two adapter defects: BPF ALU32 constraints need v3,
and distinct proof objects need distinct loader target labels. Compilation
errors stay separate from semantic refusals and cannot inherit another
form's load row. All definition labels remain trusted. The one shared patched
theorem source uses the config's current full ordered patch set in every
recipe; per-recipe partial lists otherwise misstate which source was checked.
