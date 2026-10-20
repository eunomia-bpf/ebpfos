# Original assembly: structural closure after lifting

Canonical Linux `2d3e88d9f`, original LLVM 18.1.3 IR and assembled objects,
2026-10-20. The rebuilt C++ batch lifts **28/120 bodies**, plus one constrained
caller variant; 47 names are aliases and 45 bodies remain unavailable.
This run supplies no native-function registrations or guessed KOperation IDs.
The canonical stock image lacks descriptors required by some existing
lowerings. These totals therefore are not a regression comparison with later
43-body batches that supplied a different image's descriptors.

The standalone compiler's new `--closure-report PATH` measures M2's direct
graph in memory before and after lifting and caller rebinding. It fixes the
21,462-name image denominator before introducing generated variants, resolves
IR aliases, propagates missing bodies/indirect calls through reverse edges,
and keeps all resulting direct graphs unverified. Inline assembly remains a
separate obligation. The report changes no compilation or admission decision.

| First structural barrier | Before | After |
| --- | ---: | ---: |
| Root lacks an IR body | 497 | 469 |
| Closure reaches an unavailable body | 13,767 | 14,373 |
| Closure reaches an unresolved indirect call | 1,271 | 954 |
| Closed direct graph, unverified | 5,927 | 5,666 |

**Two existing roots leave the unavailable-body barrier:** `folio_copy` and
`fixup_bad_iret`. Both reach `closed_direct_graph_unverified`. Conversely,
606 existing roots acquire explicit unavailable dependencies when original
inline-assembly transfers become direct calls; two newly lifted roots also
reach unavailable callees. This gives 608 entries and two exits, a net increase
of 606. Exposing an omitted graph edge is not a new source failure or an
admission loss. The [named transitions](transitions.csv) retain all movements.
No closure-complete verifier headline is measured by this compiler run.

The [120-body table](functions.csv) records exact remaining requirements.
Notably, `copy_mc_enhanced_fast_string` needs the real faulting-REP descriptor;
`__switch_to_asm` needs its incoming architectural stack/task context;
`asm_load_gs_index` needs typed segment/exception semantics; user accessors
need source user-access-window descriptors and recovery. Boot entries without
an observed ABI remain unresolved, while IDT setup requires typed machine
state. Breakpoint/invalid-opcode entries retain their exception contexts.
The generic SHA-256 finalization body still lacks a proved private-frame bound,
but its actual caller supplies a separately lifted `[64,65537)` length variant.
None of these requirements is replaced with a per-function implementation or
a new entry mechanism. P7/P8 remain open.

Validation: one focused C++-batch control preserves another missing callee and
an indirect call while a decoded arithmetic body closes only the direct graph.
Its first invocation ran the old executable before the rebuild finished and
refused the new option; the rebuilt invocation passes. The rebuilt lifter also
passes 18 whole-function controls and 30 private-frame controls. The former's
initial prefetch assertion matched `payload` metadata as if it were a load;
the corrected assertion checks an actual LLVM load instruction and passes.

Raw: `results/p-asm-refresh-20261020/` (`batch-closure-command.json`,
`batch-closure.log`, `assembly-closure-report.json`, `closure.json`,
`build-batch-closure.log`, `test-closure{,-ready}.log`,
`test-files{,-retry,-final}.log`, `test-private-frames.log`).
[Counts](counts.csv) and the adjacent tables are extracts of those files.
No KVM, verifier or source-equivalence result is claimed here. The memory
differential is recorded separately when completed.
