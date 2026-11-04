# Lessons

## Must read

Start with these lessons for the current work. The grouped catalog below is a reference, not a reading assignment. Recurrences belong in the existing lesson; add a file only for a genuinely new problem.

- [Shared checkout commits](lessons/shared-checkout-commits.md) — Process: explicit paths do not isolate foreign hunks within a shared file, and a failed ownership check must stop its dependent commit.
- [Shared index maintenance](../archive/lessons/shared-index-maintenance.md#shared-document-rewrite-lost-entries) — Process: edit the live index by hand and preserve other lanes' entries.
- [Whole-image course correction](../archive/lessons/whole-image-course-correction.md) — Process: pilots and documents support the whole-image compiler loop but do not replace it.
- [One whole-image batch](lessons/duplicate-image-batches.md) — Process: WK owns full runs; other lanes use focused checks rather than duplicate readers and guests.
- [Expected admission gain](../archive/lessons/zero-gain-probes.md) — Process: derive affected functions and remaining barriers from WK rows before testing a rule.
- [Regressions first](../archive/lessons/regressions-before-new-rules.md) — Process: recover lost admissions before adding more compiler rules.
- [Typed memory-model obligations](../archive/lessons/typed-memory-model.md) — Verification: field permission alone cannot establish stored-value type, lifetime or the current function's write authority.
- [Runtime fallback](../archive/lessons/native-fallback.md) — Verification: matching output through native fallback does not establish static admission or compiled execution.
- [Function and type safety units](../archive/lessons/function-type-safety-units.md) — Verification: component names cannot define write authority or layout compatibility.
- [Source completion versus loop caps](../archive/lessons/loop-caps-short-io.md) — Verification: a compiler work limit cannot justify truncating Linux I/O, retries or cleanup.
- [Synthetic entry contracts](../archive/lessons/synthetic-entry-memory.md) — Verification: NULL and bounded map arguments prove only the fixture's contract.
- [Write authority before verification](../archive/lessons/field-write-authority-after-verification.md) — Verification: post-load metadata cannot constrain the program already checked.
- [Per-function compilation](../archive/lessons/per-function-compilation.md) — Compilation: measure own-body failures separately while retaining real callees and complete closure obligations.
- [C++ product passes](../archive/lessons/product-generators.md) — Compilation: source and IR transformations belong in LLVM and BTF compiler passes rather than Python or regex generators.
- [MC lifting versus assembly spelling](../archive/lessons/exact-text-assembly.md) — Lifting: decode instructions and kernel sections rather than matching template text.
- [Machine effects](../archive/lessons/machine-flags-and-atomicity.md) — Lifting: preserve flags, operand widths, DF, neighboring bytes and atomicity as well as returned values.
- [Indirect calls](../archive/lessons/indirect-callx.md) — Compilation: callx needs field prototypes, verifier and JIT support; code generation alone is not admission.
- [Static-call bindings](../archive/lessons/static-call-bindings.md) — Compilation: an initial trampoline target does not close Linux's mutable binding.
- [Generic idiom fixes](../archive/lessons/idiom-census-before-patches.md) — Compilation: distinguish source candidates from measured failures before designing a generic lowering.
- [Cause-first failure clusters](../archive/lessons/failure-cause-clustering.md) — Compilation: crossing errors with complete idiom sets hides the largest common cause.
- [Comparable measurement cohorts](../archive/lessons/measurement-identity-drift.md) — Measurement: changed inputs, recipes or execution windows cannot support one causal compiler delta.
- [Partial stock checkpoints](../archive/lessons/partial-stock-cohort-scope.md) — Measurement: selected verdicts are feedback while whole-image admission and closure remain pending.
- [Performance attribution](../archive/lessons/performance-attribution.md) — Measurement: compiler output, verifier work and workload timing support different claims.
- [Timing across loaded copies](../archive/lessons/px2-resident-jit-timing-spread.md) — Measurement: narrow within-copy spreads can miss rankings that reverse between identical loaded copies.
- [Durable canonical inputs](../archive/lessons/canonical-inputs-tmp.md) — Infrastructure: losing exact IR and traces prevents comparable reruns.
- [Complete compiler snapshots](lessons/frozen-compiler-header-layout.md) — Infrastructure: capture relative dependencies and directory layout without mixing archived and live headers. [Fresh caller-build recurrence](../experiments/wk-whole-kernel/caller-input-replay/analysis.md) retains a stale helper-arity refusal and the checked image argument repair.
- [Shared disk pressure](lessons/disk-pressure.md) — Infrastructure: reuse canonical inputs and compress raw outputs, retaining evidence until analysis and CSV are pushed.
- [Workspace OOM scope](lessons/workspace-group-oom.md) — Infrastructure: distinguish process loss and group kills from compiler or verifier rejection.
- [Refusal deletion leaves no statement](lessons/refusal-deletion-leaves-unwritable-statement.md) — Compilation: deleting a check body or its `#endif` stops Clang before the verifier, and a skipped Kbuild target is not a compile.

One section per trap or learned fact; related records share a topic file. Read after [the design](design.md) and [the implementation plan](implementation.md). Each file records evidence, inferred causes, design trade-offs and the location of the current rule. Raw results paths identify historical artifacts; their presence today is not assumed.

## Topic catalog

The full entries are preserved in these topic catalogs and their linked lessons.

- [Recent entries](lessons/catalog-recent.md)
- [Compilation and lifting](../archive/lessons/catalog-compilation.md)
- [Verification model](../archive/lessons/catalog-verification.md)
- [Components and switching](../archive/lessons/catalog-components.md)
- [Measurement](../archive/lessons/catalog-measurement.md)
- [Infrastructure](../archive/lessons/catalog-infrastructure.md)
- [Process](../archive/lessons/catalog-process.md)
