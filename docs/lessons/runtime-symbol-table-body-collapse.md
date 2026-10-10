# The wrong symbol table made source bodies collapse to fault returns

A compiler can emit more admitted objects when supplied the wrong runtime address table, because its dispatch no longer represents the intended calls and source work disappears. Admission totals cannot validate that changed program.

## What happened

The [2026-10-06 pointer-read trial](../history/toolchain-before-end-state/v-native-read-trials/BTF-POINTER-READS.md) records a guest variant using the minimal image's address table instead of the composed runtime's actual table. It reported 237 admissions and 35 clean bindings, while 699 executable objects changed and many bodies collapsed to fault returns. `mm_alloc` reproduced the collapse with the candidate pass disabled. Restoring the runtime table reproduced the recorded object byte for byte. All results of the wrong-table variant were excluded; the corrected replay stayed 791 emitted/21 admitted and gave the candidate zero admission gain. Raw: `results/v-btf-pointer-reads-20261006.tar.gz/invalid-runtime-symbol-table/`, with original output, objects and the counterexample.

## Root cause

The recorded control isolates an input-table mismatch rather than the new pointer-read rule. Inference: source names and a plausible table obscured a change to the executable program the verifier actually received.

## Options and trade-offs

Reusing a convenient table saves preparation effort but can miscompile dispatch and erase source effects. Resolving actual identities from the intended artifact costs compiler/orchestration work and preserves the intended calls. Comparing an unchanged control's executable bytes caught this observed bug; a redundant checksum gate would not repair wrong inputs. Native-address dispatch is retired today: the compiled linker must bind actual symbols, BTF prototypes and type versions, with real callee bodies. Keeping unresolved calls unadmitted preserves fidelity and stock semantics; neither inflated admissions nor fault-only bodies establish performance.

## Decision and rule location

[Design Compilation, Loading and linking, and Measurement](../design.md) require actual compiled dependencies and source-bearing metrics. [AGENTS.md](../../AGENTS.md) requires honest raw failures and limits checks to real safety properties or observed bugs. The excluded historical totals remain evidence of the mistake.

## Notice it early

Investigate unexpectedly broad admission gains and large executable changes. Replay an unchanged source body with the candidate disabled; inspect actual call targets and fault paths before crediting the gain.
