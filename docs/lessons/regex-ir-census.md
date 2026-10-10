# Regex parsers disagreed about the same LLVM traversal census

Counting an LLVM pattern that spans PHIs and latch loads requires the real control-flow and value graph. Text matching can produce unstable scope estimates that then misdirect compiler work.

## What happened

On 2026-09-19 [commit 0129130d](https://github.com/eunomia-bpf/ebpfos/commit/0129130d) withdrew the reported 9 volatile/210 nonvolatile traversal population: independent regexes returned 9/210, 88/320, 89/322 and 408/411. It recorded the operator-corrected 99 nonvolatile shapes and distinguished that figure from the authoritative pass sidecar’s 107 offset-zero and 227 nonzero relations. This was a census correction, not admission or execution.

## Root cause

The recognizers disagreed about joining a header PHI with its defining latch load, as the commit reports.

## Options and trade-offs

Regex counts are quick but ignore LLVM grammar/CFG. An LLVM traversal costs implementation and parsing time but gives stable source meaning and matches today’s C++ product architecture. Sidecar recognition counts remain distinct from source candidates and stock verifier acceptance. No runtime performance follows from a pattern count.

## Decision and rule location

[AGENTS.md compiler architecture](../../AGENTS.md) and [design Compilation/Measurement](../design.md) own LLVM passes and honest source counts; the unstable figures were withdrawn.

## Notice it early

Run competing recognizers on the same retained module and investigate disagreement. Define the counted graph and use LLVM APIs before publishing a scope estimate.
