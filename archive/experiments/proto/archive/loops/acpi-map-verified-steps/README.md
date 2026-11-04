# Resume a physical-range list lookup after reading its next link

## Question

Can the existing compiler cut admit `acpi_map_vaddr_lookup` while preserving
its first-match range test, wrapping unsigned end arithmetic and virtual
address displacement? Completed WK `084455Z` reports this unmeasured
`loop_bound` function on **838 overlapping BusyBox paths**. These counts are
shared dependencies, not an expected isolated admission gain.

WK's STATUS still names `_find_next_bit` and allocator loops as leading
BusyBox blockers; the existing READMEs already measure them. The earlier
BusyBox next-layer functions also have prototypes. This lookup is selected
from WK's remaining BusyBox-path failures, with its exact row in
[priority.csv](priority.csv). All prototype READMEs were checked first.

The first source-only candidate was `acpi_ns_get_internal_name_length`.
Its canonical prefix compares and stores a local stack object's address,
just as in the already measured [ACPI argument construction refusal](../../../../../../experiments/proto/acpi-argument-local-prefix-boundary/README.md).
No compiler or guest is repeated for that known limitation; the selection
and retained source inspection are in [selection.csv](selection.csv).

## Setup

Extract only this function recursively from canonical LLVM 18.1.3 IR
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc`. The body already
contains the physical mapping list walk; no helper is substituted. The source
is `kernel/drivers/acpi/osl.c`. A private list supplies the same configured
96-byte map layout: links at 0, virtual base at 16, physical base at 24 and
length at 32. The global list head has private backing in each guest.

C++ [shape.cpp](shape.cpp) clones the actual IR into a record entry and uses
the unchanged [existing cut](../integer-parser-verified-steps/shape.cpp).
The original native body keeps its source loads and arithmetic. An additional
native clone records each load, including pointer and volatile flags. Private
compiled readers record matching accesses. The compiled entry receives the
physical address as i64 and truncates the size to the original unsigned i32;
the source then zero-extends it before computing the end.

Separate four-vCPU, 1-GiB KVM guests run the original native body and admitted
stock-JIT forms. The 468 fixtures use 0, 1, 2, 8, 32 or 128 list nodes; misses,
first/middle/last matches, duplicate matches and too-small mappings;
displacements 0/31/63; sizes 0/1/64/INT_MAX; and 36 cases near the unsigned
physical-address maximum. Nodes before a match exercise both rejection tests:
physical base above the request, or an insufficient end. A fixture model
independently selects the first containing mapping and its displaced pointer.
The virtual addresses are private fixture pointers, never dereferenced by the
lookup. Native and compiled runs compare full pointer results, all input bytes
and each ordered read prefix at every pending return.

## Result

| Form | Admission | Processed instructions | BPF slots | JIT bytes | Comparisons | Pending returns |
|---|---|---:|---:|---:|---:|---:|
| Original loop through the same private reader | infinite loop at instruction 43 | 67 | — | — | 0 | 0 |
| One verified step | accepted | 285 | 218 | 1,129 | 468 | 9,373 |
| Sixteen ordinary calls to that step | accepted | 354 | 281 | 1,414 | 468 | 461 |

All **936 separate-native/JIT comparisons pass**, zero errors. All 468
original-native calls also agree with the fixture model and observed clone.
Both compiled forms preserve **51,596 ordered reads** in total. Native
reads comprise 10,066 volatile list links, 9,769 physical bases, 5,792 lengths
and 171 virtual bases; each compiled form reproduces that exact sequence.
Native link observations independently count 9,373 taken backedges, matching
the single-step pending returns. Maximum pending returns are 127/7 for one
step/sixteen calls. Completion and invalid-phase entries leave every byte
unchanged; pending returns leave the result sentinel untouched.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 and
binutils 2.42; image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3, BPF `v3`. This existing diagnostic image differs from WK's L1
image and pristine upstream. Stock verifier analyses and the 1,000,000
instruction limit are unchanged. The step and sixteen-call group each receive
named global-function success. Both corrected guests pass. The initial attempt also matches, but its 117
UINT_MAX cases violate the retained `zext nneg i32` size fact and supply only
diagnostic observations. This follows the [LLVM 18 zero-extension semantics](https://releases.llvm.org/18.1.8/docs/LangRef.html#zext-to-instruction). Replace only that fixture value with INT_MAX and run
both guests afresh; no source/compiler/read adapter changes. Actual executable
and relocation sections of all three BPF objects and the native object are
identical across attempts; [code-comparison.csv](code-comparison.csv) records
that check. [initial-native.csv](initial-native.csv) explicitly marks the
out-of-domain cases. There is no source cap or changed verifier rule.

## Exact transformation for U

The sole cut is the taken edge
**`acpi_map_vaddr_lookup.bb.3 -> acpi_map_vaddr_lookup.bb.1`**.

1. On initial entry, compute `end = phys + zero_extend_u32(size)` with the
   source's ordinary wrapping i64 addition. Read the global head's next
   pointer once, with the source volatile flag. Empty list returns NULL.
2. At the loop header, read the current mapping's physical base. Read its
   size only if the base is at most the requested physical address. Compare
   the cached request end against the mapping's wrapping `base + size`.
3. If either test fails, read the current node's next pointer with the source
   volatile flag and compare it with the list head. A head successor returns
   NULL immediately. A non-head successor selects the next-node PHI, saves
   its value, sets phase 1 and returns pending **after that link read and
   head comparison**.
4. Phase 1 resumes directly at the header using the saved successor and
   cached request/end. It does not reload the head or predecessor link,
   recompute the request end, or re-test the failed node.
5. On a match, read the mapping's virtual base only then; return
   `virt + (requested_phys - saved_mapping_phys)`. Preserve the exact
   subtraction and pointer displacement; do not reread the physical base.
   The source's NULL-map exit is retained. Record completion as phase 2
   and return done. No pending return occurs on this successful path.

The record has **20 full-width cells, 160 bytes**, with 14 compiler-created
spills. Cells 0/3 are unused; cell 1 holds the original physical request,
cell 2 the size bits, cell 4 the phase, and cell 5 the full pointer result.
The source i32 size in cell 7 is zero-extended on storage and truncated on
reload, exactly as in the unchanged generic cut. No encoding is refined.

| Cell | Saved source value |
|---:|---|
| 6 | Loaded physical request |
| 7 | Size truncated to unsigned i32 |
| 8 | Wrapping request end |
| 9 | Initial head successor |
| 10 | Current mapping's loaded physical base |
| 11 | Next successor, already read before the cut |
| 12 | Completed virtual result |
| 13 | Current-node header PHI; its incoming next value is saved before pending |
| 14 | Selected-map exit PHI |
| 15 | Selected physical-base exit PHI |
| 16 | Final result PHI, including NULL exits |
| 17–19 | Existing generic PHI reload spills referencing cells 13, 15 and 14 |

[saved-values.csv](saved-values.csv) gives every cell's actual LLVM definition
and PHI inputs; [source-values.csv](source-values.csv) links those definitions
to the retained pre-cut IR. The edge cut removes the only source cycle. The
sixteen-call wrapper is a straight-line sequence of ordinary calls and returns
as soon as a call reports completion or an invalid phase. The external driver
re-enters until source completion; it imposes no list-length or result cap.

## What it teaches

Range containment is not a sorted search here: preserve list order and stop
at the first containing mapping. Preserve both unsigned additions even when
they wrap; replacing them with non-wrapping interval reasoning changes this
body's result. The 36 high-address fixtures include 16 selected mappings.
Most importantly, place suspension after the next-link read and its head test;
resumption must use that already observed link. Saving just the failed node
and rereading its link would change the observable access sequence.

This is a private immutable list experiment, not admission of live ACPI
mapping objects. The retained `nneg` size fact must also follow actual callers;
admission of a private record interface does not establish that source fact. The source requires the mapping mutex or an RCU read scope;
this measurement proves neither concurrency nor that the runtime retains that
scope and object lifetime across re-entry. Live typed-pointer storage,
write/read authority and compiled runtime re-entry remain U/RT work. No
product rule, full-image batch, native-set registration or new KOperation is
added. WK must measure any admission gain after compiler integration.

[Short analysis](analysis.md), [measurements](measurements.csv),
[boundaries](boundaries.csv), [native edges](native-edges.csv) and
[attempts](attempts.csv) retain the measured result. Compressed raw is under
`results/proto-acpi-map-20261013-02/`; the initial attempt and two source-only preflights are cited
in the analysis. Python is limited to orchestration and report extraction.
