# A valid high-alignment copy crashed LLVM's BPF expander

A source pointer's strong alignment does not mean every target backend can consume that alignment on a memory intrinsic. Rejecting or truncating the copy would lose valid Linux behavior.

## What happened

The [2026-10-05 copy-lowering report](../history/toolchain-before-end-state/p-loop-native-entries/COPY-LOOPS.md) records `copy_mm` reaching an unsupported LLVM 18 MC instruction after its 64-byte-aligned memcpy. The referenced [LLVM 18.1.3 implementation](https://github.com/llvm/llvm-project/blob/llvmorg-18.1.3/llvm/lib/Target/BPF/BPFInstrInfo.cpp) accepts scalar expansion alignments 1/2/4/8; larger values reach `llvm_unreachable`. Requesting at most eight-byte access alignment repaired emission. Large copies exceeding the backend's 128-store expansion and unsupported dynamic copies were expanded into explicit loops with their original lengths. The same report retains a late normalization failure corrected by repeated compiler worklist processing. Fifty thousand native copy comparisons checked guards and tails. Full matching-image KVM moved 730→739 emitted but stayed 13 admitted/12 clean running. Raw: `results/p-x86-next-20261005.tar.gz`; initial failures remain diagnostics.

## Root cause

The report identifies a backend implementation restriction, rather than an invalid source address or stock-verifier rejection. Inference: passing the strongest known source alignment exposed an unsupported expansion case that weaker, valid access assumptions avoid.

## Options and trade-offs

Weakening an access-alignment assumption to a supported divisor preserves the original object and byte count, with compiler effort and potentially different instruction selection. Erasing volatility, shortening copies or importing native memcpy changes the obligation and is excluded. Explicit loops preserve large/dynamic lengths, but require actual bounds or faithful continuation and can move the next failure to the stock verifier. Upstream backend repair is another option with toolchain maintenance cost. These choices fit today's automatic C++ lowering; the historical emission gain proves neither stock admission nor copy speed.

## Decision and rule location

[Design Compilation and P4](../../docs/design.md) require target-independent source semantics and complete copy/fault/ordering behavior. [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits verifier changes and bytecode repairs. The recorded alignment workaround belongs in compiler lowering, not a runtime check.

## Notice it early

Compile copies with alignments above eight and lengths on both sides of the backend expansion threshold. Distinguish backend crashes, emitted loops and verifier verdicts; compare full destination, guards, source bytes and tails.
