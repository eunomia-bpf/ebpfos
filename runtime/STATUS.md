# Lane R status

- Unified orchestration calls committed C++ passes; no deleted generators,
  Python source/IR/ELF rewrites, or verifier changes.
- M2 published de109b8a1: 1,015 canonical functions / 106,990 trace events.
  Image: /workspaces/canonical/20261005-de109b8a1/image.bzImage.
- Preparation now reads canonical.json and snapshots the cohort; new pin
  filenames and non-sleepable component FENTRY loading are integrated.
- The new System.map includes ambiguous assembly labels. C++ native-symbol
  inventory excludes 182 ambiguous names, retains 33,353 unique callable/
  storage symbols, and preserves zero-valued per-CPU storage.
- Fresh extraction completed: all 1,015 cut units emitted, no missing roots.
  Compiler plugins: 2461a94b / LLVM 18.1.3; native BTF inventory is from the
  new pin. The image-independent f696 assembly rule table is explicit.
- Six host orchestration/pin diagnostics pass. New full build is running.
- Raw: results/r-unified-de109-20261005/; work .build/r-de109-route/.
- Last R completed load remains 784 objects / six admissions on the old
  1,031-function pin; raw results/r-unified-stock-load-20261005/
  first-successful-load.log. That run installed no native bindings.
- M2's unchanged-object compatibility reload on de109 admits seven; this
  is not the fresh 1,015-function baseline and is not composed execution.
- Native typed lease and compiler bridge are implemented by S/I. Generic
  full-cohort native binding installation remains to be measured.
- Movement this step: extraction blocked -> 1,015 emitted cut units;
  fresh compiled/admitted counts pending. Unified composed count stays 0.
- Next: complete codegen, load every emitted object in four-vCPU KVM,
  then bind admitted exports and measure ordinary BusyBox compiled calls.
