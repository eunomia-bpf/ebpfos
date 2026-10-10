# LTO suffixes did not identify the same source function

Instrumenting a native runtime can renumber local LLVM functions. Reusing a numeric suffix or matching only the base name can fail to find a callback or select a different translation unit's function; a source symbol and a callable image address need a real origin match. [I native-identity report](../history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md)

## What happened

On 2026-10-05, the frozen c58 runtime's instrumentation left **44 dispatch-link failures** from renamed local symbols. [edf8f346](https://github.com/eunomia-bpf/ebpfos/commit/edf8f346) resolved source declarations using name, file/line and compilation unit against actual ELF function entries and DWARF, including header-local definitions. **5,232 definitions** resolved uniquely with **69 source-origin aliases**. Rebuilding the 44 failures cleared link; 21 then failed codegen, giving **743→766 compiled**, while retaining the prior objects unchanged. Raw: `results/i-native-identity-20261005/`. [I report](../history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md)

The matching-image four-vCPU KVM census attempted all 766 objects and still admitted ten. Those ten ran together with **637 compiled calls /zero fallbacks** and matching BusyBox output. The 23 newly emitted functions remained rejected at later BTF/import/open stages, so admission and running gains were zero. The recorded broader orchestration suite also retained five failures and one error; its focused test successes did not erase them. [I report](../history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md)

## Root cause

LTO numbering is an artifact of the particular linked module, not persistent source identity. Header functions with the same source name can belong to distinct compilation units. Inference: an address table from the uninstrumented naming space cannot resolve the instrumented space by spelling alone. [Archived dispatch design](../history/toolchain-before-end-state/indirect/README.md)

## Options and trade-offs

Guessing suffixes/base names is cheap but can change Linux's callback identity. Rejecting every changed local name is safe but blocks valid source closure. Source-origin matching costs ELF/DWARF analysis and preserves exact callable identities; missing, inline-only or ambiguous origins must remain unresolved. The historical resolver supplied native addresses, not verifier pointer authority or target closure. Today's compiler must preserve actual source functions and compiled bindings without reintroducing native imports, and measure the resulting program's stock admission separately. [Archived dispatch design](../history/toolchain-before-end-state/indirect/README.md), [design](../design.md)

## Decision and rule location

The historical resolver refused ambiguous origins and used relative source paths across snapshots. Its native binding is retired. Today's [design Compilation](../design.md) requires complete source closure and typed mutable bindings; [AGENTS.md](../../AGENTS.md) requires real compiler/image identities and honest failures. General callback closure remains open.

## Notice it early

Include two translation units defining the same header-local name and rebuild with instrumentation that changes LTO numbering. Compare resolved callable ELF entries, preserve unresolved origins, and record the next load failure rather than counting a resolved address as admission. [edf8f346](https://github.com/eunomia-bpf/ebpfos/commit/edf8f346), [I report](../history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/typed-entry/README.md)
