# Guarded-object query preparation

Recorded from `results/sc-guarded-objects-20261010/`; storage, date and raw status are in the [index](INDEX.md).

The arrival snapshot contains a C++ LLVM diagnostic reader including the SC pass. Its planned interface takes IR, BTF and named functions, prints selected function IR, and reports indirect-call source sites, recovered fields, loaded address/base/offset and bounded pointer-flow traversal through PHI, select, load and GEP values. This is diagnostic analysis code, not evidence that its proposed query ran.

At inspection, `calls.jsonl`, `selected.ll` and `build.log` were empty, with no saved invocation or terminal outcome. The [original extract](sc-guarded-objects-20261010.001.csv) records the available artifact facts. Absence of output establishes neither successful compilation nor a compiler or verifier failure. Inputs, tool identity and query results remain unknown until the owning workstream completes the run; raw is held for that work.

Current assessment: preparation only, with no KVM, admission, execution or ownership conclusion. No compiler or guest was run by this review. This bounded arrival snapshot is not silently refreshed while the producer is active.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
