# A narrow asm input did not define the whole physical register

A source assembly constraint carrying an i32 value does not necessarily clear the upper half of its physical 64-bit register. Widening that value with zero extension can change an instruction that reads the whole register.

## What happened

On 2026-10-06 [c6a431dc](https://github.com/eunomia-bpf/ebpfos/commit/c6a431dc) records a native differential rejecting the first STOSQ candidate's zero-extension of live i32 AX inputs: register coalescing retained nonzero upper RAX bits. The [whole string-store report](https://github.com/eunomia-bpf/ebpfos/blob/c6a431dc/experiments/p-planner/STRING-STORES.md) leaves those inputs opaque. It accepts only the checked constant-i32-zero case, whose actual native materialization clears RAX on that LLVM version. Final tests compared 90,009 native cases, output registers and guard bytes. Raw, including failed candidates: `results/p-string-stores-20261006.tar.gz`. The matching 1,006-root KVM comparison moved 790→791 compiled, with 22 admissions/21 running unchanged; `dup_task_struct` newly compiled and failed native-import permission. No new admitted object executed, and all 22 prior admissions were byte-identical.

On 2026-10-10 P reused native MC register dataflow for an inline CALL replaced by configured arithmetic. `clear_page`'s native caller executes XOR EAX before the site; carrying that proved high half into SHR/REP STOSQ makes the original body compile to 17 BPF instructions. Its load still stops before verification at missing `init_top_pgt` BTF. Two live-input alternative sites pass 1,024 separate native/eBPF KVM pairs; 16-bit definitions, nonzero high halves and an undefined incoming CFG edge receive no fact. Raw: `results/p-call-registers-20261010.tar.gz`; [report and CSV](../../experiments/p-asm-files/BATCH.md). This binds proved physical-register state; it does not zero-extend arbitrary i32 inputs.

## Root cause

The report directly identifies register coalescing and the invalid widening assumption. Inference: the LLVM operand's declared width was mistaken for the architectural contents of its complete constraint-bound register.

## Options and trade-offs

Zero-extending every i32 input is easy and changes Linux's original assembly behavior. Reconstructing complete register definitions requires compiler dataflow and exact constraint analysis. Retaining unsupported live narrow forms is honest but reduces coverage. The bounded constant-zero case costs little and depends on actual native materialization; it is not a blanket width rule. Today's compiler must preserve physical-register effects before emitting stock-checkable BPF; no verifier relaxation or bytecode fix can supply missing source bits. No performance benefit was measured.

## Decision and rule location

The compiler retained live narrow inputs and checked the supported zero case against native code. [Design Compilation](../design.md) owns complete instruction semantics; [AGENTS.md](../../AGENTS.md) requires real failures and bounded claims. Native MC definitions now bind proved zero high halves at fixed-register CALL sites, including calls replaced by configured alternatives. Other live narrow/wide register state remains **open**.

## Notice it early

Compare original native assembly and lifted IR with nonzero high register bits and realistic allocation/coalescing. Inspect the actual defining instruction instead of assuming that the LLVM input width zeroes the rest of the register.
