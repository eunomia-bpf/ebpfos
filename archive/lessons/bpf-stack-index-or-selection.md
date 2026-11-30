# LLVM instruction selection introduced prohibited pointer OR

A numerically equivalent address calculation can use a pointer operation the stock verifier forbids. A baseline that already fails for that reason cannot identify the effect of a newly added atomic. The [complete-array follow-up](../experiments/p-asm-files/stack-aggregate-reads-20261021/analysis.md) extends constant-address selected loads through zero-offset single-field wrappers only when every wrapper covers the complete allocation; neighboring fields, padding, effects and partial views remain excluded.

## What happened

On 2026-10-10 [7cf8d5b0](https://github.com/eunomia-bpf/ebpfos/commit/7cf8d5b0), an initial [stack-barrier prototype](../../experiments/proto/archive/native-abi/stack-barrier-entry/analysis.md)
control used a volatile eight-byte stack array and `index = len & 7`, intending
to compare that index before and after atomic OR-by-zero. The no-atomic
baseline itself rejected in KVM: Clang 18.1.3 BPF v3 emitted `r2 = r10`,
`r2 += -8`, then `r2 |= r1`. The stock verifier reported
`R2 bitwise operator |= on pointer prohibited`. Raw diagnostics are in
`results/px3-stack-barrier-20261010-04/native/guest-logs.tar.gz` and compressed
BPF disassembly alongside it. This attempt stopped before measurement.

The 2026-10-10 string-port family independently hit the same stock pointer-OR rejection at instruction 316. Typed pointer PHIs inside REP did not fix the fixture's initial aligned array index. An explicit `aligned(1)` attribute still left its large x86 arrays at LLVM alignment 16. Packed buffers with prefix/suffix guards supplied actual alignment-one storage, covering unaligned word/dword IO; this changed the diagnostic layout, not a kernel function. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-string-ports-20261010.tar.gz`, `pointer-before/`, `typed-pointer-before/`, `alignment-before/` and the final passing family. This does not repair general stack pointer OR.

The completed WK `073245` run then lost the real
`init_scattered_cpuid_features` body at this same operation: an aligned
four-word CPUID stack array became frame pointer OR a scaled index. The
compiler now reuses finite-array load lowering late in the ABI pass, keeping
one actual selected read in each constant-address block. Scoped canonical
stock KVM reproduces the old rejection at instruction 218 and accepts the
repaired global, processing 5,010 instructions with unchanged limits. A
generic private-array control matches 4,096 separate native/eBPF KVM pairs;
6,144 host comparisons and eight excluded shapes pass. This repairs the
nonvolatile integer-read subset without moving its storage or inventing a
memory contract. Volatile/atomic accesses, pointer payloads, dynamic/multiple
allocations, partial views and arrays above the existing 32-row threshold
remain outside it. Whole-image recovery awaits WK. [Analysis/CSV](../../experiments/v-verifier/STACK-ARRAY-REGRESSION-20261010.md),
raw `results/v-code-forwarding-20261010.tar.gz`, `cpuid-stock/` and
`stack-generic/`.

The [integer-record fragment control](../../experiments/v-verifier/INTEGER-RECORD-FRAGMENTS-20261010.md)
also rejects at pointer OR when indexing an array nested in its private
numeric-union record. The existing flat-array rule does not cover that
storage shape. Scalar word selection isolates the ABI test and passes the
separate native/eBPF comparison; it supplies no nested-array compiler fix.
Both attempts remain in `results/v-record-fragments-20261010.tar.gz`.

The [2026-10-11 static-record trial/CSVs](../../experiments/v-verifier/STACK-ROW-LIMIT-20261011.md)
recurs in actual `alps_process_bitmap`: a four-row bound first replaces its
unbounded frame offset with this prohibited pointer OR. A candidate lowering
retains ABI alignment only when every array address feeds scalar memory,
memset or lifetime operations; it also weakens affected access promises.
Address observations, escapes and atomics refuse the alignment change.
Addition then emits, but the same body reaches 1,000,001 processed
instructions. The candidate is withdrawn with zero Linux admissions;
8,192 separate generic native/eBPF KVM pairs agree. Raw
`results/v-stack-row-bounds-20261011.tar.gz` retains both failures and the
unshipped implementation. Solving the address operation does not solve
the remaining verifier work, and fixture agreement cannot substitute for it.

## Root cause

The [October 14 pointer-slot control/CSV](../../experiments/v-verifier/SOURCE-SLOT-READ-SLICES-20261014.md)
hits the same trap when constructing `&values[a & 1]`: LLVM emits stack
pointer OR, and KVM rejects `R9 bitwise operator |= on pointer prohibited`
before any BPF cases run. The native arm completes 2,048 cases. Using two
separately declared source pointees and selecting between them preserves the
read-slice question and passes 2,048 separate native/BPF pairs. Both attempts
are retained in `results/v-scalar-access-group-20261014/differential*/`;
this control adjustment supplies no general pointer-OR compiler repair.

The [2026-10-11 pointer-predicate regression/CSVs](../../experiments/v-verifier/POINTER-PREDICATES-20261011.md)
extends this instruction-selection trap beyond aligned addresses. WK `020934`
lost `bpf_prog_load_check_attach`: its IR combines two pointer-null comparisons,
but LLVM 18.1.3 selects OR of the pointer registers. Late Boolean control-flow
lowering, also covering zero-extended Boolean operands, independently restores
the same Linux global in KVM (171 processed instructions). The final rebuilt
object is byte-identical to the executed repair; 8,192 separate native/eBPF
pairs agree and WK credit is pending. Raw
`results/v-pointer-predicates-20261011.tar.gz` retains the original rejection,
compiler snapshot, admitted object and generic control's initial pointer-select
failure. Pointer selection and truth-value combination are distinct operations;
the final control exercises NULL/alias/distinct relationships through exports.

Inference: the backend's address optimization used the aligned stack base's
zero low bits to select OR instead of addition. Numerical equivalence did not
preserve the pointer operations the verifier permits. Moving this prototype's
target array to a global selected pointer addition; that no-atomic baseline
then admitted and exposed the separate
[stack-atomic range loss](stack-atomic-range-loss.md). Changing the target
storage was an experimental control, not a source-kernel fix.

Inspecting bytecode and establishing a passing baseline costs a small load
but prevents attribution to the wrong operation. A generic compiler treatment
would need to preserve address semantics and stock pointer provenance, under
[Design P2/P3/P4](../../docs/design.md); this prototype implements none. Its passing
global control does not claim that arbitrary stack-array indexing admits.

## Options and trade-offs

For pointer truth values, a late branch and Boolean PHI retain the original
predicates without changing address operations or argument contracts. Freeze
the new Boolean branch input so a previously unobserved poison value does not
become immediate undefined behavior. This adds control flow; numerical ORs,
sign extensions and non-null pointer identity comparisons remain untouched.
No new verifier permission or memory-provenance contract is needed. IR-only
inspection cannot catch this trap: compare the selected BPF and named body
verdicts as well as the source truth table.

Preserving the original pointer addition could retain both Linux address semantics and the operations stock checks understand, but needs a generic backend/compiler treatment and independent negative controls. Raising verifier permissions for pointer OR would change the proof model. Moving the fixture array to a global required little effort and isolated the intended atomic question, but changes storage and supplies no kernel stack-index repair. This control measures no runtime improvement.

The later constant-address dispatch preserves the original allocation and
executes only the source-selected integer load, retaining its metadata and
avoiding reads of uninitialized neighboring cells. It costs branch/code
growth and late-pass analysis; the existing 32-row threshold limits that
expansion. A backend treatment that retains pointer addition could avoid
dispatch, but was not implemented or compared here. Blanket scalar masking,
moving Linux's array or speculating every cell would need different source
proofs. The repaired scoped object has 419 translated instructions versus
508 before, including the test entry; those sizes and admission do not
establish runtime speed. These trade-offs follow the
[implemented repair and controls](../../experiments/v-verifier/STACK-ARRAY-REGRESSION-20261010.md)
under [design P2–P4/P6](../../docs/design.md).

## Decision and rule location

[Design Compilation and Verification](../../docs/design.md) require generic faithful lowering into stock-supported operations. The [prototype report](../../experiments/proto/archive/native-abi/stack-barrier-entry/analysis.md) retains this rejected baseline and labels its replacement as a diagnostic. The initial prototype implemented no product repair; the later compiler repair and its measured subset are recorded above.

## Notice it early

Load the no-change baseline first and inspect its emitted pointer operations. Establish which operation first rejects before attributing the failure to an atomic or a range change.

After optimization, inspect selected stack addresses in the actual BPF
object. Compare the old and repaired real global load verdicts, exercise
out-of-range source returns in host controls, and keep volatile, atomic and
pointer-valued exclusions visible. A focused recovery must await its
containing WK run before replacing the published whole-image loss.

## Related lessons

[Stack atomic range loss](stack-atomic-range-loss.md), [pointer round-trip origin](pointer-roundtrip-origin.md), [source alignment versus verifier storage](source-alignment-versus-verifier-storage.md).

The October 11 [argument-selector control/CSV](../../experiments/v-verifier/FINITE-SYMBOL-RESULTS-20261011.md)
recurs at a source pointer/NULL input select: LLVM emits a scalar mask AND a
map-value pointer, rejected before any eBPF cases execute. The final generic
control obtains its nullable/aliased inputs from the existing four-way producer;
8,192 separate native/eBPF pairs match. This isolates result argument decoding
and does not repair arbitrary pointer selects. Both attempts are retained in
`results/v-argument-symbol-results-20261011.tar.gz`.

The 2026-10-12 [definition-input differential/CSV](../../experiments/v-verifier/DEFINITION-PARAMETERS-20261012.md)
recurs at a pointer/NULL select: the GPL control rejects a masked frame pointer
at 16 processed instructions, before any BPF cases. Its final generic source
uses an observed volatile pointer choice; native and BPF compile that same
source. This isolates input typing and preserves pointer-null/self comparisons,
but supplies no general pointer-selection repair. Both controls remain in
`results/v-definition-parameters-20261012/raw.tar.gz`.

The October 14 [RT timer-group analysis/CSV](../archive/experiments/rt-component-runtime/hrtimer-group-analysis.md)
exposes this selection problem after repairing source loop progress. LLVM
selects an AND of a scalar mask and the initializer's real timer pointer;
KVM rejects before any timer request executes. The late C++ context packager
now lowers pointer selects to branches/PHIs after ordinary optimization.
Neither arm moves and no speculative load or integer address representation
is introduced. The host control inspects actual BPF selection; the final
separate native/eBPF guests match all queue selectors/expiry state through
eight replacements and rollbacks. Earlier failed loads and the later verbose
log ENOSPC stay distinct. Both preceding fair component executable sections
remain unchanged; arbitrary stack-index OR remains a separate obligation.

The [2026-10-17 reader-family attempts/CSVs](../experiments/p-asm-files/native-readonly-bodies-20261017/analysis.md) recur on LLVM18 BPFv4: masked offsets into an aligned stack buffer emit prohibited pointer OR and execute0 cases. Fixed unaligned buffer addresses isolate the reader family;all ten byte-count/data cases then verify and execute. This changes only the representative layout,not the compiler or any original scheduler pointer operation. The failed object and full diagnostic remain in the cited raw archive until its evidence is pushed.
