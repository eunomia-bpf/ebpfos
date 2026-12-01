# A narrow asm input did not define the whole physical register

A source assembly constraint carrying an i32 value does not necessarily clear the upper half of its physical 64-bit register. Widening that value with zero extension can change an instruction that reads the whole register.

## What happened

On 2026-10-06 [c6a431dc](https://github.com/eunomia-bpf/ebpfos/commit/c6a431dc) records a native differential rejecting the first STOSQ candidate's zero-extension of live i32 AX inputs: register coalescing retained nonzero upper RAX bits. The [whole string-store report](https://github.com/eunomia-bpf/ebpfos/blob/c6a431dc/archive/experiments/p-planner/STRING-STORES.md) leaves those inputs opaque. It accepts only the checked constant-i32-zero case, whose actual native materialization clears RAX on that LLVM version. Final tests compared 90,009 native cases, output registers and guard bytes. Raw, including failed candidates: `results/p-string-stores-20261006.tar.gz`. The matching 1,006-root KVM comparison moved 790→791 compiled, with 22 admissions/21 running unchanged; `dup_task_struct` newly compiled and failed native-import permission. No new admitted object executed, and all 22 prior admissions were byte-identical.

The distinct 2026-10-10 [inline alternative fact-binding repair](inline-alternative-input-facts.md) carries proved native high halves to the source site even when the named assembly body cannot be lifted. Its controls retain nonzero-high, partial and undefined inputs; they do not authorize blanket i32 zero extension.

The [2026-10-10 ordinary C forwarding check](../../experiments/p-asm-files/BATCH.md), [133e258d](https://github.com/eunomia-bpf/ebpfos/commit/133e258d), extends the same distinction to assembly functions declared with an i32 parameter. Native 32-bit definitions propagate through C tail wrappers only when every incoming transfer is covered and the function address does not escape. Eleven host tests pass and 1,024 separately executed KVM native/BPF pairs match; canonical stock admission of the family processes 65 instructions. The all-120 kernel result remains 34 definitions/47 aliases/39 unavailable, with no original-function admission gain. Raw: `results/p-c-abi-20261010.tar.gz`; [key CSV](../../experiments/p-asm-files/c-abi-20261010.csv). Distinct [missed assembly address uses](native-caller-address-escapes.md), [incomplete LKGS decoding](incomplete-native-caller-index.md) and [map-data classification](linker-map-data-as-code.md) now have their own evidence/trade-off records.

The subsequent [call-context repair](../../experiments/p-asm-files/BATCH.md) found that the exported `copy_mc_to_kernel` wrapper has no observed incoming native call, so its high bits remain unknown even with a complete decoder. A fact proved at one direct caller does not require every other caller to satisfy it: the compiler emits the same MC body under that input fact and rewrites only the proven calls. Eight calls in four core functions now use one six-instruction assembly variant; original unknown calls remain unavailable. Its stock check stops before the body on the original incomplete pointer prototype. Thirteen host tests and 1,024 separate KVM native/BPF pairs pass, with no new original admission. Raw: `results/p-caller-cfg-20261010.tar.gz`; [CSV](../../experiments/p-asm-files/call-contexts-20261010.csv). The full-image caller index still rejects undecoded LKGS; no missing instruction was treated as a NOP.

The next native-definition check recognizes unconditional ADC/SBB/INC/DEC/NEG/NOT/IMUL/BSWAP32 writes. The old analysis cleared a bank before testing an incomplete opcode list. Four additional inline sites now carry proved high bits; all-120 emitted assembly remains byte-identical. The isolated family leaves are unavailable with the old rule and lifted with the new rule; 1,024 separate KVM pairs match and thirteen host methods pass, including partial/wide negative cases. Both affected original functions still stop at U segmented MOV64, so original admissions remain zero. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md), raw `results/p-native32-20261010.tar.gz`. The [initial masked control](intervening-native-mov-masked-register-test.md) records the distinct test trap.

The recovered [October 9 REP family record](../history/data/p-rep-20261009.tar.gz.md) retains an earlier version of this trap. Its first successful comparison declared the helper count `i64` instead of Linux `i32`; the saved diagnostics discard that result as evidence for the canonical C-ABI body. With the correct declaration, the lifter refuses unbound incoming RDX high bits and no ABI comparison runs. A later explicit full-register caller matches 1,024 separate native/eBPF KVM pairs, with bounded source/destination negatives, but proves only the decoded REP family under that caller contract. Canonical whole-image gain, partial-fault and MCE recovery remain unmeasured. The recovered CSVs keep both comparisons, the failed ABI attempt and exact source/driver identities separate; widening a diagnostic signature is not a source repair.

## Root cause

The [2026-10-11 register fast-path repair](../../experiments/p-asm-files/BATCH.md)
found the same mistake in ordinary scalar lifting: an i32 `r` input read
through `${1:q}` became `zext i32` with no decoded definition. Six host
controls expose that choice. The fast path now tracks the constraint's
available bits and the complete bank defined by each decoded 32/64-bit write;
unknown wider reads defer to the common MC state and its native caller facts.
Four host methods pass, and 1,024 separate native/BPF KVM pairs check decoded
MOV32/ADD32/masked-zero SHR32 followed by full-register reads. Both compiler
arms emit identical objects for that valid family; unbound inputs are refusal
controls and were not executed. No image gain is claimed. Raw:
`results/p-register-width-20261011.tar.gz`; [key CSV](../../experiments/p-asm-files/register-widths-20261011.csv).

The report directly identifies register coalescing and the invalid widening assumption. Inference: the LLVM operand's declared width was mistaken for the architectural contents of its complete constraint-bound register.

## Options and trade-offs

Zero-extending every i32 input is easy and changes Linux's original assembly behavior. Reconstructing complete register definitions requires compiler dataflow and exact constraint analysis. Retaining unsupported live narrow forms is honest but reduces coverage. The bounded constant-zero case costs little and depends on actual native materialization; it is not a blanket width rule. Today's compiler must preserve physical-register effects before emitting stock-checkable BPF; no verifier relaxation or bytecode fix can supply missing source bits. No performance benefit was measured.

## Decision and rule location

Intersecting all proved native callers recovers full-register facts through C wrappers without adding runtime work. Unknown callers, recursive proof cycles and address escapes retain unknown bits, at lost coverage and additional analysis effort. Source signatures alone remain insufficient; the successful family neither closes the kernel caller index nor measures image gain.

The compiler retained live narrow inputs and checked the supported zero case against native code. [Design Compilation](../../docs/design.md) owns complete instruction semantics; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires real failures and bounded claims. Native MC definitions now bind proved zero high halves at fixed-register CALL sites, including calls replaced by configured alternatives. Other live narrow/wide register state remains **open**.

## Notice it early

Compare original native assembly and lifted IR with nonzero high register bits and realistic allocation/coalescing. Inspect the actual defining instruction instead of assuming that the LLVM input width zeroes the rest of the register.

The [13b51708 integer-definition repair](https://github.com/eunomia-bpf/ebpfos/commit/13b51708ce73fa718a3a7659ca887372a29c5662)
also demonstrates why a positive control needs an old/new dependency check:
an intervening MOV32 made both compilers lift the first fixture. The corrected
source control removes that later definition before attributing the 0→2 leaf
gain. No new original admission follows from the matching 1,024 KVM pairs.
[Separate test trap and evidence](intervening-native-mov-masked-register-test.md).

## Pointer/count result transport, 2026-10-11

The first progress proof could not admit `rep_stos_alternative`'s result ABI:
its tail subtracts from ECX and zeroes the upper count bits. Treating that as
an unconditional 64-bit decrement would lose Linux's width semantics.
The [scoped analysis/CSV](../../experiments/p-asm-files/register-progress-20261011.md)
retains LLVM's range queries: the paired wide counter is `[0,4294967288)`
and the narrow counter at subtraction is `[8,0)`. Matched incoming edges
prove their low-word correspondence; those ranges prove zero upper bits and
no subtraction underflow. Only the result-transport proof widens its equation;
the actual operations and recovery paths stay intact. The helper newly
compiles but its load stops before the body at an unknown-size pointer
prototype. One separate native/eBPF KVM family covers bounded narrow tails
and early exits, with 1,024 matches; it does not provoke faults. Failed setup
and corrected host checks remain in `results/p-register-progress-20261011.tar.gz`.

## Related lessons

[Inline alternative input facts](inline-alternative-input-facts.md), [resolved branch facts](mc-branch-register-facts.md), [BPF call ABI](bpf-call-abi.md), [stack byval slots](asm-stack-byval-register-slots.md).
