# A typed export lost its native pointer kind at the original global body

An export’s retained native pointer contract does not automatically reach a second globally checked source function. A valid source record pointer can become a generic whole-record memory argument at that internal call boundary.

## What happened

On October 5 V observed `avg_vruntime` receiving an untrusted native cfs_rq pointer in its export, then failing the original global body’s generic 256-byte span check against `load_weight`. The C++ metadata rule applied the existing arg:untrusted contract only to uniquely matching original native global definitions with a published admission root. Focused executable sections were unchanged. Full matching KVM moved 7 to 9 admissions among 784 objects: `__x64_sys_rseq` and `sigaction_compat_abi`. In this configuration those bodies already returned ENOSYS or were empty. No field-access recovery or composed execution was demonstrated by these gains. Raw: `results/v-btf-source-globals-20261005.tar.xz`. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Root cause

Stock global functions are checked from their own argument contracts. A wrapper’s type and provenance facts were not the original global’s emitted declaration. Source/native matching is descriptive, not a lifetime or write grant. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Options and trade-offs

Inlining or making a helper static can preserve caller facts but changes verification structure and needs real linkage justification. Keeping the actual global body and emitting its uniquely matched stock untrusted contract preserves the source ABI without instructions, at metadata-analysis effort. Guessing by inherited names could tag compiler adapters incorrectly. Skipping ambiguous types is conservative with lower coverage. This fits today’s accurate typed globals and stock checking, but proves neither trust nor mutability nor speed. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Decision and rule location

The rule required actual LLVM symbol/debug identity, unique native FUNC/record, matching ABI and parameter index, and published entry; conflicting graphs remained unavailable. [Design Types and layouts/Verification](../design.md) and [AGENTS.md](../../AGENTS.md) own accurate source contracts and real admission. The described boundary loss was repaired in scope; general typed source closure remains open. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).

## Notice it early

Inspect parameter tags on both the export and original global after full lowering. Keep read-only write failures and empty/configured-away bodies separate from evidence of useful memory access. [source-global comparison](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/v-verifier/BTF-SOURCE-GLOBALS.md).
