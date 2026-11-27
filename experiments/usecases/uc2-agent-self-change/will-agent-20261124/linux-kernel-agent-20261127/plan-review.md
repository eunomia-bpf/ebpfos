# Plan review (2026-11-27)

Fresh read-only reviewer linux_plan_review inspected the plan and existing
profile/build implementation. Verdict: no scientific or execution blocker.
The build-disk/profile-kernel path stages kallsyms, emits BUILD_START/END and
uses the shared RIP sampler. The workload is the official7.1.8 tinyconfig then
make-j4 vmlinux. Whole-vCPU co-run attribution is correctly limited to screening;
matched scoped paired execution must establish candidate benefit. Five-pair
rules, failure retention and coordinator-cohort non-repetition are explicit.
The example --duration spacing was corrected before commit/preparation.
No extra gate, test or profiling run was requested.

## Follow-up1: retained prefix and two C versions

The same reviewer inspected the proposed definitions and frozen source
contracts. It found no semantic defect blocking production/admission.
For kernel_init_pages, the two actual callers pass a contiguous buddy range;
the frozen direct mapping makes kmap/kunmap an address/no-op pair and the
existing architecture clear_pages accepts the whole range. Positive-count
handling preserves non-positive no-write behaviour and avoids zero-length
entry into an unrolled architecture loop. KASAN disable/enable stays outside.
For __rmqueue_pcplist, rmqueue_bulk returns the number actually appended and
both call paths hold the PCP lock, so added-count0 is equivalent to the second
empty-list test. Accounting, removal and bad-page retry remain.
The conclusion is limited to legal allocator inputs, the original lock
contract and declared configurations, not arbitrary page/list states or a
BPF proof. Real producer, ordinary/site and execution results remain needed.

## Follow-up2: C memset zero-range version

Final static follow-up found no semantic defect for legal contiguous allocator
ranges. The positive count, original configuration fallback and KASAN interval
remain; unsigned-long length arithmetic does not overflow in the frozen
x86_64 valid-order range, and memset zeros the same bytes. This is limited to
the stated direct mapping/configurations and valid allocator inputs. LLVM may
emit an intrinsic, expansion or a provider call; the presence of a resident
memset symbol does not establish actual binding or ordinary/site admission.

## Fresh continuation review: zap-present-single-call (2026-11-27)

Reviewer zap_plan_review read the new plan section, replacement helper,
original mm/memory.c and containing call chain, existing prepare.py target
selection, complete2085 profile and both retained version ledgers. Verdict:
no source-semantic or execution-design blocker to the proposed producer and
ordinary/site preflight. Production, changed-root identity, actual binding,
admission and benefit remain unobserved; this is not their acceptance.

The C transformation is equivalent under the existing function/caller
contracts. The null-page and should_zap_folio exits are unchanged. The
folio_test_large/max_nr short-circuit predicate and optional folio_pte_batch
call have the same evaluations and order. On the small branch nr=1 supplies
the original literal; on the large branch nr supplies the same returned batch
count. Both branches invoke zap_present_folio_ptes once with identical
arguments and return that same count. nr is an unexposed local, so its new
initial assignment adds no shared access. PTE clearing, dirty/accessed bits,
RSS/rmap updates, userfaultfd markers, TLB accounting and force flags remain
inside the unchanged callee with the original lock and lifetime assumptions.
No new runtime check, skipped condition or configuration choice is added.

The publication target is correctly the containing __zap_vma_range, not only
a standalone emitted zap_present_ptes that the image might never call.
Existing prepare.py substitutes the helper in the logical mm/memory.c TU
and passes __zap_vma_range through entry_functions/targets; its source call
chain includes zap_p4d/pud/pmd/pte_range, do_zap_pte_range and the helper.
The plan already calls for inspecting actual emitted root/body/binding before
execution. That resolves the real remaining compilation/inlining uncertainty;
no extra synthetic test or image rebuild is needed. A dry-run does not show
that the compiler retains the proposed structural change. LLVM can recreate
separate paths or already merge them. Identical code is therefore correctly
retained without a timing cohort.

The admission rationale is modest but decision-relevant supporting work.
The complete profile has20 root samples out of6512 all-vCPU samples, versus
9 for next_uptodate_folio. It does not attribute them to the build PID, and
most sampled PCs precede the changed branch/call region rather than measure
its instruction-cache cost. It cannot predict a large speedup or explain
a future paired delta. Existing APIC/MMIO and already-tried/refused candidates
make this a runnable new comparison; its potential code-size/branch saving
remains a hypothesis. Losing constant-nr specialization may produce a slower
candidate. Either result bounds this C representation on this workload, not
the central thesis. No further baseline or wider workload is required.

The unchanged image root is the correct current-practice control. Existing
full Linux7.1.8 tinyconfig/make-j4 vmlinux and build wall seconds preserve the
application question. The one original five-pair matrix, same cgroup/path/
placement/settings, prewritten median(candidate-control)<0 rule, integrity
and publication/restoration conditions are executable in the retained runner.
Service tails and contention are retained without new thresholds. Failed or
incomplete rows stay visible; no quiet-host selection, repeated cohort,
tuning or paper edit is introduced. Actual queue commands and raw input IDs
will complete reproducibility as each already-planned stage is prepared.

The parent subsequently confirmed the inherited batching comment was updated
to describe the single-call shape, without a logic change. No additional
experiment, check, grant or implementation change is requested by this review.
