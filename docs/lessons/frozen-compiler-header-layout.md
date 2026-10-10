# A frozen compiler build omitted headers and flattened their paths

A compiler snapshot must preserve both its committed dependencies and their relative directory layout. Headers left by a previous build can hide an incomplete snapshot or override the intended revision.

## What happened

The whole [2026-10-06 snapshot report at e4ce6417](https://github.com/eunomia-bpf/ebpfos/blob/e4ce6417/experiments/p-planner/SNAPSHOT-HEADERS.md) records cold preparation missing `asm_string_store.h`; the inventory snapshot also missed `koperation_result.h`. Full preparation then failed because flattened `subprograms.h` could not resolve `../debug_linkage.h`. The repair copied committed headers with their directory layout, compiled C++ sources separately and supplied native metadata overrides their own frozen revision's headers. Cold and reused-directory controls included deliberately invalid flattened headers and an older revision removing an optional header. Eighteen plugins and two metadata tools then prepared successfully. Raw: `results/p-frontier-20261006.tar.gz`. Its 90,009 native comparisons were host diagnostics; no new KVM or admission gain was claimed.

## Root cause

The report identifies incomplete dependency capture and a changed include-path meaning. Inference: warm-build residue made snapshot validity depend on earlier work rather than the selected compiler revision.

## Options and trade-offs

Building from the live tree avoids snapshot maintenance but can mix concurrent revisions. Flat copying is cheap and breaks relative includes or precedence. Preserving small committed compiler inputs and their layout costs preparation effort while keeping real source semantics and stock-verifier inputs stable. Clean or poisoned-directory controls catch this observed bug; copying canonical IR, BTF or images is unnecessary and prohibited by disk policy. This is infrastructure repair with no product runtime or performance claim.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns explicit-path concurrent work and honest identities; [implementation disk policy](../implementation.md) forbids canonical copies. [Design Compilation](../design.md) assigns product compilation to C++ LLVM/libbpf. Snapshot dependencies belong in the orchestration, not duplicated repository rules.

## Notice it early

Prepare once in an empty directory and once after switching frozen revisions. Check which physical headers are consumed, including relative includes and obsolete files in the build root, before running a cohort.
