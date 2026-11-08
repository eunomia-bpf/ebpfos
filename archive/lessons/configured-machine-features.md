# Feature selection and the native oracle had to match the guest

A Linux assembly body may depend on boot CPU features. Comparing or lowering the wrong alternative can change semantics; an unsupported native instruction cannot supply an execution oracle.

## What happened

[Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) record feature-aware section repair in October. The [opcode archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md) retains OSPKE=0 specialization and unknown/dynamic-query exclusions. The [file-assembly archive](../history/2026-10-10-p-asm-files-rounds.md) records a KVM CPU rejecting the original AVX512 oracle with an illegal instruction. The instruction’s compiled form alone was therefore not a paired execution result.

Caller-register analysis missed 11 configured `rep_stos_alternative` CALLs; configured-only analysis then lost an inactive `__clear_pages_unrolled` prototype proof.
Retaining both proofs gives one lifted-body gain and no losses; BPF aggregate-return codegen remains open. The rule remains Design P1/P4.
Evidence: `results/p-caller-configured-20261010.tar.gz`, nine host controls and 1,024 separate native/eBPF KVM pairs, zero differences.

The October 3 [single-alternative report](https://github.com/eunomia-bpf/ebpfos/blob/af17ef5c0a7465bea11e82588cc1d02587b9dd75/archive/experiments/u-imports/SECTION-CONVENTIONS-ALTERNATIVES.md) selected 815/1,693 sites from a matching four-CPU named vector, leaving unknown features explicit. The [auxiliary report](../archive/experiments/u-imports/SECTION-CONVENTIONS-AUX-ALTERNATIVES.md) distinguishes 393 known-absent sites, 57 known-present sites and 120 sites with an unrecorded bit; only the first 450 were decidable. Unknown is not the same as false. The [nested report](../archive/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md) follows Linux's last-eligible replacement rule, including an unknown first entry followed by a known eligible second entry. These selection facts do not supply the selected instruction's semantics or pointer authority.

At 23:18 UTC on October 3, [67a60a3a](https://github.com/eunomia-bpf/ebpfos/commit/67a60a3a85c49aed76557b60b1fd8db2a42a1792) replaced the incomplete named view with all 24 capability words from the matching guest's `boot_cpu_data`, using a read-only tracepoint BPF probe. The [whole report](https://github.com/eunomia-bpf/ebpfos/blob/67a60a3a85c49aed76557b60b1fd8db2a42a1792/archive/experiments/u-imports/SECTION-CONVENTIONS-GUEST-FEATURES.md) says all 318 prior bits agreed and now resolves FSRS=0 plus 120 auxiliary, eleven exception-spanning and fourteen other unknown-feature sites. Raw: `results/u-features-20261003/guest4/`. The 999-root full-feature run changed 260→261 emitted/94→94 admitted; the sole extra object, `get_fs_type`, had no inline-assembly site, so no causal admission gain is attributed to the vector. Clang/LLVM 18.1.3 and real four-vCPU matching-image KVM loads remain diagnostic source-entry admissions. [Saved stage outcomes](../history/data/u-sections-20261003.tar.gz.outcomes-003.csv).

The recovery's [feature extract](../history/data/u-sections-20261003.tar.gz.features.csv) instead contains three earlier named vectors: 288 initial rows, 318 revised rows and 288 deliberately absent-control rows. Those 894 records are not the separate full 768-bit capture. Its [complete historical writer](https://github.com/eunomia-bpf/ebpfos/blob/af17ef5c0a7465bea11e82588cc1d02587b9dd75/archive/experiments/u-imports/extract-guest-features.py) explicitly leaves unnamed header bits unknown, preserves comments separately and sets bit 117 (`ALWAYS`) to one. Known zero and a missing row must remain distinct in a compiler input.

## Root cause

Inference: source availability and encoding validity were being asked to stand in for the actual configured machine path.

## Options and trade-offs

Specializing known image feature values can remove unreachable alternatives and improve code, but assumptions must match the runtime and changes require retirement/recompilation. Leaving dynamic features intact preserves fidelity with more control flow. Using a different CPU oracle may provide diagnostic semantics but is not the same-machine performance comparison. Correct feature/section interpretation costs effort and fits P4/P8.

Reading only printed CPU names is simple and preserves explicit unknowns, but Linux may patch on unnamed capability bits. Capturing the matching kernel's complete vector costs a real guest observation and a source-layout-aware reader; it improves configured selection without proving the selected operation or a different CPU's oracle. Defaulting unrecorded bits to zero risks a different Linux path. Keeping unresolved alternatives costs code-generation coverage, while selecting a decisive known final replacement can be faithful even with an earlier unknown candidate. These choices leave stock budgets and analyses unchanged; no runtime speed benefit was measured. [Configured report](../archive/experiments/u-imports/SECTION-CONVENTIONS-GUEST-FEATURES.md), [Design Compilation, P4/P8 and Measurement](../../docs/design.md).

## Decision and rule location

[Design Compilation and P4](../../docs/design.md) require configured section semantics and same-source native differential evidence; specialization assumptions follow Per-process kernels level 1.

The historical vector gap was repaired for that image, while complete configured source/section closure remains **open** under [implementation.md](../../docs/implementation.md). The old native-import/arena route is retired, and the 94 admissions supply no current boot or replacement credit. [Recovery scope](../history/data/u-sections-20261003.tar.gz.md).

## Notice it early

Record actual guest features and selected alternatives. Preserve native illegal-instruction failures and withhold execution claims when the oracle never ran.

## Related lessons

[nontext sections](nontext-sections.md), [assembly stack and vectors](assembly-stack-and-vectors.md), [measurement identity drift](measurement-identity-drift.md).

## Constant source versus live alternative text (October17)

The [seventh WK entry cut](../experiments/wk-whole-kernel/ready-entry-round7/analysis.md) cold-refuses `emulate_vsyscall_gp` and `mm_free_global_asid` before loading. Their actual structured native-text reports say `constant_source_has_unresolved_native_text_variants`,with retained `.altinstructions` sites. The shared cause reader now attributes that real structured refusal to `native_text: unresolved runtime text variants`(P),rather than collapsing it into exit status1 or a verifier rejection. An accepted text report cannot supply that refusal. [Cold rows](../experiments/wk-whole-kernel/ready-entry-round7/preparation.csv),raw `results/wk-ready-entry-round7-20261017T213730Z/prepare/`. The compiler's original refusal remains unchanged;site discovery and source own admission do not establish configured text equivalence.


### October19: fresh source ABI retention does not discharge native patch choices

The complete31 remaining native-boundary/text-refusal roots plus5 controls now run through the shared fresh-C pipeline:16 move past the recorded boundary stop and7 newly link (12 together,controls lost0),but14 constant bodies retain unresolved native text alternatives. Their exact section/offset/feature rows and five positive/negative guard controls remain in the [application evidence](../experiments/p-asm-files/native-entry-tail-20261019/analysis.md). Preserving the C ABI is not a configured-text completion witness; do not remove the native text check just because the source becomes constant.
