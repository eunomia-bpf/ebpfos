# BTF still required a result that the compiled function no longer returned

Dead-result elimination can leave an LLVM function returning void while its retained source debug prototype still says int. Emitting that original result as the physical BPF signature makes the stock verifier require a register that the actual function need not define.

## What happened

On 2026-10-10 [3c3b569c](https://github.com/eunomia-bpf/ebpfos/commit/3c3b569c) repaired `map_lsapic_id`, whose optimized LLVM body returns void but whose source debug signature returns int. Stock rejected `R0 !read_ok` on the nullable argument-packet exit. The [regression report](../../experiments/v-verifier/REGRESSIONS-20261010.md) and [key CSV](../../experiments/v-verifier/REGRESSIONS-20261010.csv) retain an isolated old-metadata rejection at 44 processed instructions. Correct physical metadata restores the original Linux body's independent admission and complete load at 100 instructions.

The combined retained-comparison/seven-argument discarded-result control admits at 516 instructions and matches 4,096 native/eBPF KVM pairs across six output words. These comparisons cover both repairs, not an isolated void-only execution gain. Binary BTF, idempotence and unchanged native ABI checks accompany the report. LLVM 18.1.3 uses separate native canonical and BPF #108 guests; raw is `results/v-wk-regressions-20261010.tar.gz`. WK's next full-run delta was still pending. This lane did not rerun those controls.

## Root cause

The source result description survived an optimization that legitimately removed the physical result. Source linking metadata and the actual emitted calling convention therefore described different contracts. Requiring an integer result from the latter created the rejection; merely having a recognizable source type did not make that description correct.

The [pruned integer-result follow-up](../../experiments/v-verifier/PRUNED-INTEGER-RESULT-20261010.md) records the same producer/description mismatch with a partially retained record. LLVM's `DW_CC_nocall` prototype still returned the 80-bit `arg_track`, while `arg_join_imprecise` physically returned one `i64`. That stale result also blocked complete four-register argument recovery. Describing the live scalar before fragment recovery preserves the original logical signature and every executable instruction. Canonical stock KVM changes rc −22 to rc 0 at 39 processed instructions; 4,096 separately booted native/eBPF pairs match under the recorded valid frame-input domain. Pointer and float payloads, ordinary/unoptimized descriptions and the native target remain excluded; containing WK credit is pending. Its adjacent CSVs retain the source equality, binary section equality, failures, guest identities and compressed member audit.

## Options and trade-offs

Keeping the stale result requires an undefined register and correctly fails stock checking. Synthesizing a zero return adds executable behavior and conceals the ABI mismatch. Preventing all dead-result elimination retains unnecessary work. Describing the actual void result while retaining the original signature as `ebpfos.source.value-abi` costs metadata handling and scope rebasing, with no changed call, return or runtime instructions. It preserves Linux semantics and source linking information, fits [Design P2–P4/P9](../design.md), and requires no verifier change. Performance and whole-image credit were not measured separately.

## Decision and rule location

[`normalizeVoidResultABI` and `normalizePrunedIntegerResultABI`](../../tools/componentizer/component_link/value_debug.h) own BPF-only physical-result normalization for definitions and declarations; [the ABI debug pass](../../tools/componentizer/abi_debug_pass.cpp) invokes them. The latter uses the optimizer's noncallable source-prototype marker and integer-only source eligibility, without reconstructing eliminated fields or granting pointer authority. [Design Compilation](../design.md) owns faithful source/physical contracts, and [AGENTS.md](../../AGENTS.md) owns unchanged verifier semantics and honest measured scope.

## Notice it early

Compare optimized LLVM return types with binary BTF after extraction and argument packing. Include discarded source results, nullable packet exits, declarations and repeat-pass controls. Keep the logical source prototype available without presenting it as an executable return requirement.

## Related lessons

[Debug type recovery](debug-type-recovery.md), [late builtin reads](late-builtin-address-reads.md), [defined return registers](probe-defined-return-register.md), [return ABI versus parameter facts](return-abi-versus-parameter-type-facts.md).
