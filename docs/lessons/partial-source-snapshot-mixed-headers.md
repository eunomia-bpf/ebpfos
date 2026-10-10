# A partial compiler snapshot mixed two copies of its headers

A baseline build archived only `tools/componentizer/plan/`, then resolved
its relative `../idioms/` includes through the live checkout. Those headers
included the live `../plan/` again. `#pragma once` sees distinct files, so
LLVM compilation failed with 17 redefinitions in `koperation_binding.h` and
`koperation_emitter.h`. This was a source-snapshot error, not an LLVM ABI
change. Archiving the enclosing `tools/componentizer/` tree restored one
copy of each included header and built the baseline plugin.

Evidence: `results/p-port-io-20261010.tar.gz` contains
`build-baseline.log`, `build-baseline-linked.log` and the scoped compiler
comparison; [analysis/CSV](../../experiments/p-asm-files/BATCH.md). Relative
include dependencies belong to a compiler snapshot just as shared libraries
belong to a frozen executable. This adds no product check or runtime gate.
