# Lessons

## Must read

Start with these operational lessons for the current work. Historical compiler and verification lessons record the behavior of their original cohorts; current check integration is specified by [AGENTS.md](../AGENTS.md) and [verifier/README.md](../verifier/README.md). The grouped catalog below is a reference, not a reading assignment. Recurrences belong in the existing lesson; add a file only for a genuinely new problem.

- [Shared checkout commits](lessons/shared-checkout-commits.md) — Process: explicit paths do not isolate foreign hunks within a shared file, and a failed ownership check must stop its dependent commit.
- [Incremental rule loses its trigger](lessons/incremental-rule-loses-its-trigger.md) — Build: a `FORCE` target whose recipe runs an already-incremental stage re-does the whole corpus; declare the real inputs.
- [CMake retains an omitted launcher](lessons/cmake-cached-launcher.md) — Build: explicitly pass an empty launcher when ccache disappears, so mutable configurations clear the old cached path.
- [Job arguments are checked before submit](lessons/job-arguments-are-checked-before-submit.md) — Operations: a job that dies in under a second failed at its command line, not its work; read the tool's own argument handling and the trial's `worker.log`.
- [A source file can be lent to another program](lessons/image-link-source-is-lent-to-other-programs.md) — Build: `runtime/link/image_link.c` is `#include`d by `image_export.c`, `native_result_control.c` and a test, so a static it appears not to assign can be one of theirs; deleting it compiled `image-link` byte-identically and broke `image-export`.
- [A base change invalidates every stage that reads it](lessons/base-change-invalidates-every-stage.md) — Build: naming $(NATIVE) on one stage's edge left every other stage stale, so the image booted but loaded no component; and a generated include must keep its mtime or make restarts for ever; also fires with no base change, when a PHONY `native` relinks and copies over `inputs/native.*` on an mtime difference alone, expiring every prepared entry.
- [A cancelled job outlives its receipt](lessons/cancelled-job-outlives-its-receipt.md) — Operations: a queue stop reached only the runner, so make and its children held a shared lock for nine minutes after the receipt said `Killed`; the runner now reaps the job's session, and long stages go in separate jobs; a closing `end` line with `returncode 143` means SIGTERM, its absence means SIGKILL, and `aggregate_budget_exceeded` alone decides whether memory is the cause; a SIGKILL runs no handler, so after a `Killed` receipt check `ps` for the job's own `make` and stop it -- 2026-11-19 it built for 44 minutes after its receipt ended.
-- a `Done` job is not a finished step: Pueue also labels a stopped wait `Done` while its trial `receipt.json` says `returncode 1`, so read the job's own artifact; and a wait queued behind a measurement needs `TIMEOUT` unset or above the measured projection, because `wait-and-build` returns 3 without building when the marker has not appeared (2026-11-20).
- [A job directory holds several trials, and pueue runs one of them](lessons/a-job-id-may-hold-another-lanes-trial.md) — Operations: two lanes submitting at once interleave job ids, so a job directory can contain another lane's `request.json` beside yours; the trial path in `pueue status --json` is the only authority for which request runs, and a submission is verified by opening that file, never by listing the directory.
- [Pueue labels a started job with its dependency's verdict](lessons/pueue-labels-a-started-job-with-its-dependencys-verdict.md) — Operations: a job queued behind a failing dependency is re-labelled "Dependency failed" while it is still building; its `worker.log` and its process are the truth, and only an empty log means it never ran.
- [A reused boot directory holds the previous attempt's receipt](lessons/reused-boot-directory-holds-the-previous-attempts-receipt.md) — Build: the export receipt in a reused boot folder can describe an earlier attempt and report success for a boot that printed nothing; compare each file's mtime with the attempt's start, and decide on the serial transcript.
- [A resumed rung live can run on the wrong image](lessons/a-resumed-rung-live-can-run-on-the-wrong-image.md) — Build: the old join compared only the Native path; the repaired resume compares each attempt's saved input size/mtime before stages. Missing legacy observations stay unrecorded, and time ordering against current files cannot recover a historical image identity.
- [Shared index maintenance](../archive/lessons/shared-index-maintenance.md#shared-document-rewrite-lost-entries) — Process: edit the live index by hand and preserve other lanes' entries.
- [Whole-image course correction](../archive/lessons/whole-image-course-correction.md) — Process: pilots and documents support the whole-image compiler loop but do not replace it.
- [Regressions first](../archive/lessons/regressions-before-new-rules.md) — Process: recover lost admissions before adding more compiler rules.
- [Typed memory-model obligations](../archive/lessons/typed-memory-model.md) — Verification: field permission alone cannot establish stored-value type, lifetime or the current function's write authority.
- [Runtime fallback](../archive/lessons/native-fallback.md) — Verification: matching output through native fallback does not establish static admission or compiled execution.
- [Function and type safety units](../archive/lessons/function-type-safety-units.md) — Verification: component names cannot define write authority or layout compatibility.
- [Source completion versus loop caps](../archive/lessons/loop-caps-short-io.md) — Verification: a compiler work limit cannot justify truncating Linux I/O, retries or cleanup.
- [Synthetic entry contracts](../archive/lessons/synthetic-entry-memory.md) — Verification: NULL and bounded map arguments prove only the fixture's contract.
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
- [Retained cohort rule-link ABI skew](lessons/retained-cohort-rule-abi-skew.md) — Infrastructure: a retained pair's kernel can predate two loader ABI legs at once, so a publication errno is a cohort mismatch until the pair is rebuilt.
- [A receipt's contents can belong to an earlier attempt](lessons/receipt-contents-predate-the-run.md) — Process: check a file's mtime against the run's start, separate parameters (which may carry over) from its return code and counts, read the producer's clamps before inferring concurrency from a command line, and never read an absent mtime as absent work when the writer skips identical files.
- [A census that reports fewer rows than its plan](lessons/census-row-count-must-equal-plan.md) — Verification: a capped total fork count plus a successful guest rc turned 7,688 never-attempted entries into "incomplete" verdicts; reuse worker slots, state a missing entry as such, and compare rows with the plan.
- [A census family is counted from the full diagnostic](lessons/census-diagnostic-full-string.md) — Verification: grouping by a 60-character prefix of `first_diagnostic` split one family into a fake "untyped" population; read the full verdict line.
- [One make per build tree, and compiling one object counts](lessons/one-make-per-build-tree.md) — a lane's own `make kernel/bpf/verifier.o` rebuilt objtool while a queued native build ran, and that build died on a missing `.vmlinux.export.o`.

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
- [A component package keeps its compile-time types](lessons/component-package-keeps-its-compile-time-types.md) — Build: an empty-prerequisite rule ends the compile chain, so a recompiled frontend never reaches the packaged object and the loader rejects an extern whose array count changed.
- [`versions.csv`'s `*_bytes` are characters of disassembly text](lessons/versions-bytes-are-disassembly-text.md) — `versions.py:300-301` sums `len(line)` over objdump output, so 5,483 for `alloc_pid` sits beside 318 instructions, a 2,632 B section and a 2,098 B image body; and reading the image's tier table to `_end` instead of `__ebpfos_aot_tiers_end` yields 57,151 rows instead of 43,657.
- [The loader's `linked`/`restored` lines count programs, the receipt counts entries](lessons/loader-linked-lines-count-programs-not-entries.md) — A table-published selected body prints `linked 0`/`restored 0` while its receipt reads `linked_entries 1`: `linked_count` skips `table_only` entries and `entry_bound()` does not. Read the receipt, and `linked_operations`, before calling a publication empty.
- [A variant sliced by line numbers must be diffed before it is spliced](lessons/variant-slice-must-be-diffed-before-splice.md) — A definition copied by line range that drops one brace splices the file's later definitions into the function; clang reports "function definition is not allowed here" 33 lines later. Diff the variant against its source span and check brace balance first.
