# A configured inline alternative lost the native caller's register facts

A configured alternative can replace an assembly call with ordinary instructions that consume the same physical input registers. If caller facts are attached only to a successfully lifted assembly body, those facts are unavailable when the replacement instructions need them, even though the actual native caller establishes them.

## What happened

On 2026-10-10 [ff6f59e7](https://github.com/eunomia-bpf/ebpfos/commit/ff6f59e7) binds native MC register facts to the source inline-call site independently of assembly-body lifting or rebinding. `clear_page`'s actual native caller executes XOR EAX before the site; the configured SHR/REP STOSQ alternative therefore receives a proved zero high half. The [P table](../../experiments/p-asm-files/BATCH.md) and [key CSV](../../experiments/p-asm-files/call-registers-20261010.csv) record its original body newly compiling to 17 BPF instructions. Missing `init_top_pgt` BTF stops its load before any stock-verifier attempt; this is no own-body admission.

Twelve host CFG controls include partial definitions, nonzero high halves and an undefined incoming edge; two register controls retain unsupported inputs. The configured live-input arithmetic control admits on the canonical guest at 40 processed instructions but executes no case there because syscall test-run returns -524. Separate native and test-run-enabled matching L1 guests execute 1,024 matching pairs. The 120-function MC inventory remains 34 lifted/47 aliases/39 unavailable, with 75 bound native inline sites and no lost lifted body. Raw: `results/p-call-registers-20261010.tar.gz`. This workstream did not rerun these observations.

## Root cause

The repair makes source-site binding independent of an assembly definition's availability. Inference from that separation: coupling facts to the later lifting/rebinding result could discard evidence required by the configured replacement. The logical i32 operand alone remains insufficient evidence for the upper physical register bits; native definitions and every incoming edge must establish them.

## Options and trade-offs

Assuming zero high halves for all narrow operands is cheap and changes Linux assembly behavior. Refusing every alternative lacking a lifted original body is conservative but loses source facts the native image already proves. Binding exact native facts at the source site adds CFG/constraint analysis and metadata handling, while retaining unknown, partial and genuinely clobbered inputs. This fits [Design P1/P2/P4](../../docs/design.md) without stock changes or extra runtime checks. More compilation can expose later BTF/dependency failures; neither speed nor whole-image admission gain was measured.

## Decision and rule location

[`bindNativeInlineRegisters`](../../tools/componentizer/plan/asm_file_batch.h) attaches proved banks to source calls; [the inline lifter](../../tools/componentizer/plan/asm_inline_lifter.h) consumes them. [Native caller analysis](../../tools/componentizer/plan/asm_caller_registers.h) owns the actual register dataflow. [Design Compilation](../../docs/design.md) owns faithful instruction inputs; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns measured scope and verifier semantics.

## Notice it early

Use a configured alternative whose named original body is unavailable, and inspect facts before instruction lifting. Pair a real 32-bit definition with 16-bit, nonzero-high and undefined-edge controls. Report source compilation, BTF preparation, stock load and execution separately.

## Related lessons

[Narrow physical registers](narrow-asm-input-upper-register-bits.md), [resolved branch facts](mc-branch-register-facts.md), [configured machine features](configured-machine-features.md), [test-run availability](test-run-not-execution.md).
