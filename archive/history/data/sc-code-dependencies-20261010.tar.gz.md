# Used initializer function values enter the compiled dependency graph

Recorded from `results/sc-code-dependencies-20261010.tar.gz`. The C++ collector and ordinary source splitter compare code references from instruction operands and used aggregate initializers against selected canonical `20261006-2d3e88d9f` roots, with Clang/LLVM 18.1.3 and source base `969557a6d`. Canonical IR remains in place. The [producer analysis](../../archive/experiments/sc-static-calls/CODE-DEPENDENCIES-20261010.md) records completed host query and controls, with no KVM run.

The [selected roots](sc-code-dependencies-20261010.tar.gz.selected-roots.csv) resolve headerless `roots.tsv` as function and reported import, cross-checked against named final JSONL records. The [dependency changes](sc-code-dependencies-20261010.tar.gz.dependency-delta.csv) and [checks](sc-code-dependencies-20261010.tar.gz.checks.csv) show recovery of retained function values beyond direct calls, with unchanged indirect/assembly counts. Baseline/new/worklist inventories remain indexed. Cyclic initializer and alias walks cache only completed traversals; debug metadata and retention lists introduce no dependencies. Unresolved mutable callback targets stay unresolved.

The [transitive paths](sc-code-dependencies-20261010.tar.gz.transitive-paths.csv) distinguish firmware roots that reach the import through existing callees from direct root inventory recovery. The [saved target verdicts](sc-code-dependencies-20261010.tar.gz.saved-target-verdicts.csv) are observations copied from the earlier WK context, not fresh SC loads. RCU and ACPI dependencies still lack checked own-body success, so supplying a symbol does not establish closure admission. The [priority ranking](sc-code-dependencies-20261010.tar.gz.priority.csv) orders unresolved groups from completed WK `132432`; it is no execution frequency, cost estimate or new admission delta.

The [host controls](sc-code-dependencies-20261010.tar.gz.host-controls.csv) retain missing libbpf include-path failures separately from completed graph/extractor/unit-context controls. Completed unit-context checks report stable unit bytes, changed used metadata retained and equal full IR/BPF ELF. Empty successful build/query logs alone do not supply KVM evidence.

Current assessment: this repairs dependency accounting while preserving source graphs; it supplies no current whole-image gain, dynamic dispatch or replacement equivalence. The [earlier preparation](sc-code-dependencies-20261010.md) is now linked to this completed archive. No image compilation round, trampoline compilation, entry execution or eBPF BusyBox boot is claimed.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
