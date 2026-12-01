# Regex parsers disagreed about the same LLVM traversal census

Counting an LLVM pattern that spans PHIs and latch loads requires the real control-flow and value graph. Text matching can produce unstable scope estimates that then misdirect compiler work.

## What happened

On 2026-09-19 [commit 0129130d](https://github.com/eunomia-bpf/ebpfos/commit/0129130d) withdrew the reported 9 volatile/210 nonvolatile traversal population: independent regexes returned 9/210, 88/320, 89/322 and 408/411. It recorded the maintainer-corrected 99 nonvolatile shapes and distinguished that figure from the reported pass sidecar’s 107 offset-zero and 227 nonzero relations. This was a census correction, not admission or execution.

The corrected 99 is expressly attributed to the maintainer in [0129130d](https://github.com/eunomia-bpf/ebpfos/commit/0129130db110105bc93cdfc782596dc120945ac8). Its one-file TODO patch supplies neither a replacement parser nor per-candidate rows from which this workstream could reproduce that population. The count must therefore remain a reported correction. The same patch identifies a nonvolatile direct pointer load in `wake_up_var` as an example and distinguishes that source family from the sidecar's accepted families: all 107 offset-zero relations have volatile progress loads, while 26 of the 227 nonzero-offset relations have volatile loads. These are contemporary report figures, not a new canonical-IR census or 99 admitted loops. Neither uniqueness by function nor a common denominator between the populations is established by that patch.

## Root cause

The recognizers disagreed about joining a header PHI with its defining latch load, as the commit reports.

The [complete discovery function at 0129130d](https://github.com/eunomia-bpf/ebpfos/blob/0129130db110105bc93cdfc782596dc120945ac8/tools/component-gen/ebpfos_pointer_provenance_pass.cpp), `discover_pointer_traversal_loops`, explains why source candidates and accepted relations cannot be equated. It requires a leading pointer PHI with exactly two incoming edges and a pointer-sized progress load on one incoming edge. A direct load through the induction pointer must be volatile. A nonzero-field case instead requires a constant-offset GEP from the induction pointer, in the load's block, whose only user is that load; its eight-byte access must fit the source element's ABI span. The latch must branch back to the header through exactly one successor and carry `mustprogress` loop metadata. The function accepts a header only when it finds exactly one candidate. Those are recognition conditions, not a census of all Linux traversals.

The same [source and sidecar writer](https://github.com/eunomia-bpf/ebpfos/blob/0129130db110105bc93cdfc782596dc120945ac8/tools/component-gen/ebpfos_pointer_provenance_pass.cpp) records function/instruction positions, incoming count, access width, offset, object span and volatility for each relation. This supports inspecting the graph the pass accepted. It does not establish that a recognized field is a list link, that the pointed-to object remains alive, or how many nodes the traversal visits. Those limits are inferred from this function's checks, rather than recovered failing controls. The object span is an access bound, not a traversal bound; see [timed loop truncation](timed-loop-truncation.md) for the separate source-progress problem.

## Options and trade-offs

Regex counts are quick but ignore LLVM grammar/CFG. An LLVM traversal costs implementation and parsing time but gives stable source meaning and matches today’s C++ product architecture. Sidecar recognition counts remain distinct from source candidates and stock verifier acceptance. No runtime performance follows from a pattern count.

Relaxing the direct-load volatile condition would increase potential coverage but needs a source meaning and alias argument. The contemporary [correction](https://github.com/eunomia-bpf/ebpfos/commit/0129130db110105bc93cdfc782596dc120945ac8) explicitly leaves open whether that condition is deliberate conservatism or an unjustified exclusion. Changing Linux loads to volatile merely to match the recognizer changes their compiler contract and is not supported by this census. A generic LLVM graph analysis costs more than regex matching, but fits today's C++ compiler and can distinguish source membership, recognized patterns and actual verifier admissions. Neither stable recognition nor `mustprogress` metadata alone supplies the finite bound or safe continuation required by [today's design](../../docs/design.md).

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) and [design Compilation/Measurement](../../docs/design.md) own LLVM passes and honest source counts; the unstable figures were withdrawn. The census correction is settled; faithful lowering and admission of the excluded source traversals remain open. The historical volatility question has no resolved patch or guest result in this evidence.

## Notice it early

Run competing recognizers on the same retained module and investigate disagreement. Define the counted graph and use LLVM APIs before publishing a scope estimate. Report whether a row counts a header, relation or function, and identify excluded shapes. For this observed ambiguity, compare a direct nonvolatile load, a direct volatile load and a constant-field load at the graph level; these are proposed diagnostic comparisons, not controls executed by this workstream.
