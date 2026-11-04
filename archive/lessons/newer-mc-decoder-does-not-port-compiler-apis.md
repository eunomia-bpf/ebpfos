# A newer MC decoder did not make the compiler compatible with its LLVM

Improved instruction decoding in a newer LLVM does not establish that a compiler written against an older LLVM can build against the new headers. Decoding coverage and compiler API compatibility are separate dependencies.

## What happened

On 2026-10-10 [9649df01](https://github.com/eunomia-bpf/ebpfos/commit/9649df012af40acf54b0f7026697393e87e33db3) retained a withdrawn incoming-register probe. The combined LLVM 20.1.2 build failed with 17 errors, including changed GEP offset containers, MCStreamer section arguments, incomplete scalar-evolution types and ambiguous MCRegister conversions. The final diagnostic kept the LLVM 18.1.3 compiler and ran LLVM 20 MC in a separate helper process. Nine LKGS sites then decoded and indexing completed, but the all-120 overlay stayed byte-identical at 35 definitions/47 aliases/38 unavailable plus one variant. [Batch and CSV](../../experiments/p-asm-files/BATCH.md), [archive analysis](../history/data/p-mc-index-20261010.tar.gz.md), raw `results/p-mc-index-20261010.tar.gz: probe-build.log` and `reproduction.txt`. There was no KVM, full-image load or admission gain.

## Root cause

The build used the complete older compiler headers with a different LLVM API. The retained diagnostics identify concrete API/type mismatches; the successful standalone helper covers only its MC metadata query, not the full compiler or register-transfer semantics.

## Options and trade-offs

Porting the whole compiler could unify the toolchain and improve opcode support, but requires broader API and semantic controls and effort beyond this probe. A separate decoder isolates the question cheaply and keeps the frozen compiler unchanged, at process/metadata transport cost. It cannot silently grant semantics to unknown opcodes. Keeping LLVM 18 alone avoids integration work but retains the observed decoder gap. None changes stock verifier limits or Linux effects; a product port would need faithful lowering and a measured WK result under [Design P2/P4/P9](../../docs/design.md). No performance comparison ran.

## Decision and rule location

The isolated helper was diagnostic and the candidate was withdrawn. [Design Compilation](../../docs/design.md) owns LLVM MC lifting; [Implementation](../../docs/implementation.md) owns whole-image attribution. No supported compiler-version change follows from this result.

## Notice it early

Build the actual compiler headers against the proposed LLVM before interpreting a decoder-only success as compiler support. Retain the failing APIs and separate tool identities. Compare the emitted overlay after any recovered input facts.

## Related lessons

[Incomplete caller index](incomplete-native-caller-index.md), [missing decoder utility header](mc-decoder-missing-string-utility-header.md), [LLVM attribute construction](llvm-elementtype-attribute-construction.md).
