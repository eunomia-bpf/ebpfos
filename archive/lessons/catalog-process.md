## Process

- [A compiler worker disappeared without a completion event](worker-lifetime-across-supervisor-command.md) — Detached resume later survived supervisor turns without implementation; process survival, delivery and undiagnosed termination are separate.
- [Historical test-patch and trajectory replay limits](historical-test-patches-and-trajectories.md) — Missing replay actions, environments, concrete patches and evaluator contracts summarized with their original evidence.
- [A review judged an extension interface as a different research goal](review-criteria-versus-declared-goal.md) — A review can reject an OS extension interface for failing to be a unique application or an end-to-end acceleration, even though those are different proposed goals.
- [A failed review generator was treated as a weak design direction](generation-failure-versus-research-evidence.md) — Failure to obtain a generated design review is missing evidence about that direction, rather than evidence that the direction is weak.
- [Bibliography metadata disagreed with the primary sources](bibliography-metadata-versus-primary-source.md) — A reachable URL or a compiling citation does not establish correct authors, publication identity or support for the cited claim.
- [Run workflow displaced the implementation description](implementation-description-replaced-by-run-workflow.md) — A description of builds, checks and result storage can occupy the space where a reader needs to understand the actual compiler or kernel mechanism.
- [Undefined design shorthand obscured the actual behavior](undefined-design-shorthand-obscured-behavior.md) — Internal workload labels and compressed design terms can conceal which operation, object or correctness condition a statement means.
- [A rewrite removed required semantic observations](rewrite-erased-semantic-obligations.md) — A clearer or shorter document can lose a required behavior or measurement while still retaining its research question and compiling successfully.
- [A writing review lacked its starting baseline](missing-writing-entry-baseline.md) — A final review cannot reliably detect what a rewrite removed if it has no record of the text at entry.
- [The described action set exceeded the implemented ABI](design-action-set-outran-implemented-abi.md) — A design can describe useful actions that the current program cannot express.
- [Review findings used the wrong data domain and execution state](review-data-domain-and-execution-order.md) — A review can report a blocker when it mistakes a mask for a count, a per-boot assertion for an aggregate, or a reused variable’s later value for its earlier state.
- [Renaming an unchanged protocol would reset its attempt history](renamed-protocol-reset-attempt-budget.md) — A new target or result-family name does not make an unchanged experiment scientifically distinct.
- [Several documents appeared to own the current claims](competing-current-claim-documents.md) — Old claim bodies and a July tracker recommending a deleted target outlived their current owners.
- [Writing refinement silently narrowed the research goal](silent-goal-narrowing.md) — A milestone can become a replacement objective when cautious wording and review edits reduce the intended system to the subset already implemented.
- [The parent branch name was not the kernel submodule's ref](submodule-upstream-ref.md) — Publishing the pinned kernel required its existing upstream rather than the parent's branch name.
- [Existing component interfaces were mistaken for the research gap](novelty-from-interface-or-execution-format.md) — A typed component interface or a change of execution format does not establish a new live operating-system replacement result.
- [Project prompts stopped already-authorized implementation](artificial-authorization-stops.md) — A prompt or skill can impose coordinator-only roles, repeated preflights or blanket dirty-tree stops after the operator has authorized useful work.
- [Supervisor activity and retry timing did not track real work](automation-activity-and-retry.md) — Stale process evidence, threshold equality and an observation-based retry clock could obstruct authorized continuation.
- [Archiving a document removed a live orchestration input](cleanup-external-document-consumers.md) — Document cleanup can break a tool that still expects a canonical path.
- [Shared index edits lost or duplicated lesson entries](shared-index-maintenance.md#shared-document-rewrite-lost-entries) — Hand-edit the live index, search the exact target first and check both missing entries and duplicate occurrences.
- [Pilots and documents displaced the whole-image compiler](whole-image-course-correction.md) — Local closures and extensive design work provided little whole-kernel progress.
- [Splitting an idiom’s design and implementation delayed correction](split-idiom-ownership.md) — Per-CPU design and code needed one owner able to change both.
- [Competing whole-image batches caused memory pressure](../../docs/dev/lessons/duplicate-image-batches.md) — Independent full runs duplicated parsing and guests on the shared host.
- [Testing rules with no expected admission gain](zero-gain-probes.md) — A plausible idiom fix could not move functions with other unresolved barriers.
- [New rules accumulated while old admissions regressed](regressions-before-new-rules.md) — Broad pass cleanup and changed contracts could invalidate formerly admitted bodies.
- [A successful retry inherited the failed base verdict](retry-selection-coverage-consistency.md) — Select and describe the actual admitted retry, including when the original root failed compilation.
- [Removing an architecture required removing its consumers](transitional-removal.md) — Retired recipes and adapters could restore deleted transitional mechanisms.
- [Checks without a safety property obstructed delivery](unnecessary-admission-gates.md) — Retired claim gates, signatures and byte-distinct role checks exceeded their properties; dry-run cleanup was not a guest result.
- [Concurrent Git operations needed explicit-path commits and retries](../../docs/dev/lessons/shared-checkout-commits.md) — Index locks and remote ref races occurred during this documentation lane.
- [Adding timing overflowed the compact cause-ranked report](report-timing-page-budget.md) — Appending another section exceeded the existing one-page publication limit.
- [A repeated report appended an inherited timing as another current result](repeated-report-inherited-timing.md) — Repeated formatting must replace the generated annotation while preserving prior raw timing and distinguishing a queued replay from a measurement.
- [Native asm-goto flag outputs need a working oracle](asm-goto-native-flag-output.md) — The saved initial native flag-output mismatch remains distinct from the later explicit SETC comparison.
- [Asm-goto results can remain live on recovery successors](asm-goto-recovery-results.md) — Source stores and PHI edges retain incoming-register obligations; only unobserved successor results may be omitted.
- [A matching native comparison can use an invalid source alias](native-word-array-alias-oracle.md) — Matching saved byte-region attempts retain their native word-array aliasing limitation; they do not establish the later corrected fixture's execution.
- [Standalone jump threading needs analysis-manager proxies](jump-threading-needs-analysis-proxies.md) — Registering cross-manager proxies removed a diagnostic alias-analysis crash; the repaired trial still supplied no frame proof.

- [Narrow source words can carry wider target register state](narrow-loop-register-state.md) — Backedge zero-extension preserves the proved source word width through BPF instruction selection; the scalar control admits while xattr retains its jump-limit stop.
- [Importing native bodies must preserve LLVM definition users](native-import-definition-users.md) — Global preparation retains alias definitions and removes replaced internal declarations; use traversal preserves checked call sites without repeated image scans.
- [Cached build logs keep the producer's source paths](relocated-build-inputs.md#cached-build-log-origin-paths) — Replayed argv can name another snapshot with identical contents; replace its actual source operand rather than an assumed current path.

The [native observer/direct-entry coexistence lesson](observer-occupies-direct-entry.md) retains the October17 WK switch refusals and unchanged-image lifecycle repair;the call-span analysis and adjacent CSVs preserve all failed and corrected attempts.

- [Userspace kernel-log input policy](devkmsg-native-input-policy.md) — Native `/dev/kmsg` rewrites a zero userspace facility to LOG_USER and rate-limits records by default; preserve failed native controls before comparing compiled behavior.

- [Bulk-memory NULL guards must precede the operation](bulk-memory-null-guard-order.md) — Leading intrinsics escaped later scalar checks;dynamic zero-byte operations must preserve their no-access path.

- [Dynamic-pointer backing storage](dynptr-backing-storage.md) — The frozen L1 helper rejected stack storage; owned map-value backing admitted the local-buffer client.

- [Diagnostic options must be validated before mutation](diagnostic-options-before-mutation.md) — Status-only lifetime fields once returned EINVAL after unlinking live exports; both runtime services now refuse them before effects.

- [Metadata-only bitcode writing changed generated instructions](bitcode-use-list-order.md) — Preserving use-list order removed five unrelated instruction differences; three BTF-only differences remain explicit.

- [A guest TeX cache missed a newly used font](guest-paper-font-cache.md) — Package the cache from the current host PDF build; retain font-download failures separately from passing proofs and native executions.
