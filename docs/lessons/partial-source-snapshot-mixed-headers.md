# A partial compiler snapshot mixed two copies of its headers

A compiler snapshot that captures one directory while resolving its relative dependencies through the live checkout is not a self-contained baseline. It can mix two copies of the same headers, failing compilation before a comparison can test either LLVM or the proposed lowering.

## What happened

On 2026-10-10 [23a0c901](https://github.com/eunomia-bpf/ebpfos/commit/23a0c901) recorded the port-I/O baseline failure.
A baseline build archived only `tools/componentizer/plan/`, then resolved
its relative `../idioms/` includes through the live checkout. Those headers
included the live `../plan/` again. `#pragma once` sees distinct files, so
LLVM compilation failed with 17 redefinitions in `koperation_binding.h` and
`koperation_emitter.h`. This was a source-snapshot error, not an LLVM ABI
change. Archiving the enclosing `tools/componentizer/` tree restored one
copy of each included header and built the baseline plugin.

LLVM 18.1.3 built the scoped plugins. The final [assembly analysis and 89-row CSV](../../experiments/p-asm-files/BATCH.md) compare old/new MC rules with matching L1 BTF; this host build repair establishes neither a stock admission nor a guest execution by itself. The final family comparison has its separate measured scope.

## Root cause

Relative includes crossed from archived `plan/` into live `idioms/`, then back into live `plan/`. Header inclusion guards apply to the distinct file identities, so the repeated definitions were real. The before/after build logs and larger-tree repair support this diagnosis; no LLVM ABI change was isolated.

## Options and trade-offs

Archiving the enclosing compiler source tree keeps the actual relative dependency graph together at modest source-storage/build effort. Archiving only one directory is cheaper and produced the mixed-header failure. Reusing live dependencies avoids copying but cannot serve as that historical baseline when they differ. Flattening or rewriting includes adds maintenance and changes the build recipe unnecessarily. No canonical IR/BTF/image copy is needed. These choices affect experiment effort and trustworthy attribution, leaving Linux semantics, unchanged stock checks and runtime performance intact; they fit [Design P2/P9/Measurement](../design.md). A host baseline build remains diagnostic evidence.

## Decision and rule location

Evidence: `results/p-port-io-20261010.tar.gz` contains
`build-baseline.log`, `build-baseline-linked.log` and the scoped compiler
comparison; [analysis/CSV](../../experiments/p-asm-files/BATCH.md). Relative
include dependencies belong to a compiler snapshot just as shared libraries
belong to a frozen executable. This adds no product check or runtime gate.

[AGENTS.md](../../AGENTS.md) owns honest experiment scope, and [Design Measurement](../design.md) owns matched source/compiler comparisons. The repaired snapshot contains compiler source, not duplicate canonical assets.

## Notice it early

Follow every relative include before choosing the snapshot root. Inspect actual resolved header paths when a frozen baseline reports redefinitions, and distinguish archived from live file identities. Retain both failed and corrected build logs rather than attributing a pre-experiment failure to the measured compiler rule.

## Related lessons

[Frozen header layout](frozen-compiler-header-layout.md), [current baseline](current-baseline-before-candidate.md), [compiler artifact races](shared-build-output-races.md), [failed producer retention](failed-producer-object-retention.md).
