# BTF retained the source result instead of the physical result

Dead-result elimination can remove all or part of a function's return while
debug information retains the original source result. Using that logical
description as the physical BPF signature can require an undefined register
or describe a scalar register as an aggregate.

## What happened

On 2026-10-10 [3c3b569c](https://github.com/eunomia-bpf/ebpfos/commit/3c3b569c) repaired `map_lsapic_id`, whose optimized LLVM body returns void but whose source debug signature returns int. Stock rejected `R0 !read_ok` on the nullable argument-packet exit. The [regression report](../../experiments/v-verifier/REGRESSIONS-20261010.md) and [key CSV](../../experiments/v-verifier/REGRESSIONS-20261010.csv) retain an isolated old-metadata rejection at 44 processed instructions. Correct physical metadata restores the original Linux body's independent admission and complete load at 100 instructions.

The combined retained-comparison/seven-argument discarded-result control admits at 516 instructions and matches 4,096 native/eBPF KVM pairs across six output words. These comparisons cover both repairs, not an isolated void-only execution gain. Binary BTF, idempotence and unchanged native ABI checks accompany the report. LLVM 18.1.3 uses separate native canonical and BPF #108 guests; raw is `results/v-wk-regressions-20261010.tar.gz`. WK's next full-run delta was still pending. This workstream did not rerun those controls.

The October 13 [cached-tree removal prototype](../experiments/proto/archive/loops/rb-erase-cached-verified-steps/analysis.md)
first expects the current header's pointer result. Canonical
`rb_erase_cached` instead defines `fastcc void`, and source preparation
refuses the mismatched expectation before emitting a leaf. The exact physical
definition remains in the compressed preflight record. The corrected native
prototype calls it as void, comparing tree/cache effects rather than an
unavailable return value. The generic returning-step wrapper has its own
completion status and diagnostic zero cell; it does not change the original
native function or claim a source zero result. All 4,008 separate-native KVM
comparisons pass. Whether the source/header difference came from result
elimination or source evolution was not isolated here; the actual IR ABI is
the observed contract. No product metadata repair or admission gain is claimed.

## Root cause

The source result description survived an optimization that legitimately removed the physical result. Source linking metadata and the actual emitted calling convention therefore described different contracts. Requiring an integer result from the latter created the rejection; merely having a recognizable source type did not make that description correct.

On 2026-10-10 [4907f340b](https://github.com/eunomia-bpf/ebpfos/commit/4907f340bbc033239c9f291bd7bff7cb1835d1d9)
published the [pruned integer-result follow-up](../../experiments/v-verifier/PRUNED-INTEGER-RESULT-20261010.md).
LLVM's `DW_CC_nocall` prototype still returned the 80-bit `arg_track`, while
`arg_join_imprecise` physically returned one `i64`. That stale result also blocked
complete four-register argument recovery. Describing the live scalar before
fragment recovery preserves the logical signature and every executable
instruction. Canonical stock KVM changes rc −22 to rc 0 at 39 processed
instructions; 4,096 separate native/BPF pairs match in the stated valid frame
domain. Pointer/float payloads, ordinary/unoptimized descriptions and the native
target remain excluded; containing WK credit is pending. Its CSVs retain source
and section equality, failures and guest identities. Partial retention extends
the same physical-versus-logical contract trap rather than another ABI rule.

## Options and trade-offs

Keeping the stale result requires an undefined register and correctly fails stock checking. Synthesizing a zero return adds executable behavior and conceals the ABI mismatch. Preventing all dead-result elimination retains unnecessary work. Describing the actual void result while retaining the original signature as `ebpfos.source.value-abi` costs metadata handling and scope rebasing, with no changed call, return or runtime instructions. It preserves Linux semantics and source linking information, fits [Design P2–P4/P9](../../docs/design.md), and requires no verifier change. Performance and whole-image credit were not measured separately.

For a pruned record, reconstructing eliminated fields invents a physical
aggregate that LLVM no longer returns and adds work. Describing every debug
record as scalar would misdescribe ordinary records or pointer payloads.
The supported optimized, noncallable, integer-only subset costs eligibility
and fragment analysis, retains logical linking information and changes no
executable instruction. [260 host pairs and exclusions](../../experiments/v-verifier/PRUNED-INTEGER-RESULT-20261010.md)
support that scope, without extra guest execution or a universal ABI proof.
Unrestricted independent scalar admission remains separate from diagnostic
caller masks; neither repair measures an isolated runtime cost.

## Decision and rule location

[`normalizeVoidResultABI` and `normalizePrunedIntegerResultABI`](../../tools/componentizer/component_link/value_debug.h) own BPF-only physical-result normalization for definitions and declarations; [the ABI debug pass](../../tools/componentizer/abi/abi_debug_pass.cpp) invokes them. The latter uses the optimizer's noncallable source-prototype marker and integer-only source eligibility, without reconstructing eliminated fields or granting pointer authority. [Design Compilation](../../docs/design.md) owns faithful source/physical contracts, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verifier semantics and honest measured scope.

## Notice it early

Compare optimized LLVM return types with binary BTF after extraction and argument packing. Include discarded source results, nullable packet exits, declarations and repeat-pass controls. Keep the logical source prototype available without presenting it as an executable return requirement.

Check partially retained records as well as void results, and keep effective
caller inputs separate from raw request words. [Input-reporting lesson](differential-request-words-versus-call-arguments.md).

## Related lessons

[Debug type recovery](debug-type-recovery.md), [late builtin reads](late-builtin-address-reads.md), [defined return registers](probe-defined-return-register.md), [return ABI versus parameter facts](return-abi-versus-parameter-type-facts.md).

The [caller follow-up/CSV](../../experiments/v-verifier/LIVE-RESULT-CALLERS-20261010.md)
applies the already pushed live-result repair to `fill_from_stack` with its
real `arg_join_imprecise` body. Canonical stock KVM removes the callee's stale
record-return rejection, then reaches `The sequence of 8193 jumps is too
complex.` Both executable sections are byte-identical; 492 load instructions
process 12,001 before versus 130,564 after. Zero globals independently succeed,
zero new admissions, no caller execution. A metadata repair can expose the
next ordinary verifier limit without changing code; retain both diagnostics
and leave the limit unchanged. WK's containing full-run delta remains pending.
