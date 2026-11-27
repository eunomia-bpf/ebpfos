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

## Fresh RESULT REVIEW: zap-present-single-call (2026-11-27)

Reviewer zap_result_review independently read the proposed source and original
mm/memory.c, plan/plan review, producer2105 preparation and changed logical TU,
real2108 origins/ordinary diagnostics and controls, completed2110 site report,
queue receipts and retained sites-2108 archive plus the two-row ordinary CSV.
No producer, guest, replay, test, tool or paper change was run by the reviewer.

### Judgment

- Run status: valid, complete production and ordinary/site preflight. The
  application performance comparison was not executed because the submitted
  candidate is not admitted by its planned ordinary path.
- Tested hypothesis: inconclusive for faster full Linux builds. No build
  delta or keep/withdraw performance decision exists for this version.
- Research value: dependency-only for the requested gain experiment; the
  observed refusal can remain in the existing RQ5 admission-boundary record.
  A completed job/report is not an independent performance contribution.
- Paper impact: mechanism/workload boundary, not a direct thesis challenge,
  functional-equivalence proof or detected memory-safety defect.
- Next decision: retain this version as refused before measurement. Do not
  run its five-pair cohort or reinterpret either counterfactual rejection as
  failure of the running Native kernel. Return to profile-guided selection,
  using this exact unsupported-operation evidence to avoid an unchanged replay.

### Root identity and source meaning

The producer's changed TU preserves the containing __zap_vma_range C body
and changes only zap_present_ptes as planned. Both original and candidate
preparation emit one publication root named __zap_vma_range with
text_target=true; candidate image.tsv selects it. Source metadata includes
zap_present_ptes and the original inlined PTE walk. Thus this is not merely
an unused standalone helper proposal. The actual root component section
changes from10976B to11056B. This does not support the proposed root-code-size
reduction. Original outlined-helper and candidate import/binding differences
also prevent treating full ELF size as a controlled runtime metric.

The C argument equivalence in the plan remains reasonable: small folios use
nr1, large folios use the same folio_pte_batch result, and the same cleanup
callee receives the same arguments once with the original side-effect order.
That source argument is separate from actual admission, JIT behavior and
functional execution. Producer original_field_facts=true reuses the existing
original-field contract path; it is not the strict no-exemption construction
used by the separate memory-safety-fix corpus. No new exemption was introduced.

### Actual ordinary and site evidence

2105,2108 and2110 each have selected terminal rc0 receipts. The ordinary
program verdicts, rather than wrapper status, are both rejected with errno-22.
Original PC66 processes65 instructions; candidate PC68 processes66. Both
first diagnostics are program-of-this-type cannot use helper bpf_unspec#0,
with source comment cpufeature.h:101 and preceding page-table-walk context.
The logs are untruncated, submitted-input/direct loads unambiguous, and both
unchanged-exporter controls also return-22. Both records mark native_sequence
true. Those flags are not evidence of successful native fallback execution.

The corresponding current source expression is the asm-goto CPU-feature
operation in _static_cpu_has. The refusal occurs while analyzing the earlier
page-table walk, before evaluating the changed PTE cleanup call region. It
therefore establishes an unsupported-operation boundary of the current
ordinary loading path, not a proof that the C refactor is wrong, slower,
unsafe or unable to terminate. No later code or callee safety is established
by the short analyzed prefix.

The independent site report separately records original rejected with one
normal_verifier failure and1138 pending premises; candidate rejected with one
normal_verifier failure and1060 pending. These report-only pending totals
are not executed violations or new kernel gates. They do not establish a
safety gain from the lower candidate count. The archived report and two-row
zap-present-single-call-ordinary.csv agree with the original raw records.

No publication, entry execution, restoration measurement, service-integrity
comparison or task timing exists. The frozen image, no-new-check rule and
prewritten workload/settings remain intact. There is no evidence requiring
a replay of this preflight, a broader correctness test or a new cohort.
An alternate supported version may be considered on its own source/mechanism
merit; this record gives no authority to alter verifier rules, grants or the
frozen image in order to time the rejected package.


## folio-single-advance PLAN REVIEW (fresh independent reviewer, 2026-11-27)

Reviewer folio_plan_review read the actual original function and xas_next_entry,
replacement C, producer dry, complete2085 profile and both retained version
ledgers. No blocking scientific or executability defect found. First entry
and each failed iteration still advance exactly once; original continue runs
the tail advance, candidate continue runs the next head advance. Both return
immediately on NULL. Retry, reference, locking, reload, flags, unlock and put
retain their order; no concurrent read is combined. Successful lock/reference
ownership is unchanged.

This is a new independent entry, but only9/6512 mixed-vCPU samples; no
build attribution or expected gain follows. Joining inline sites is a concrete
code-generation hypothesis, though the compiler may already merge them.
Producer dry names the correct source/recipe/entry; actual production and
ordinary admission are pending. Matched frozen image/full Linux build,
placement/scope/services and prewritten five-pair median-difference rule are
fair. Retain identical/refused code without timing. Source/production/
admission alone remain dependencies; no extra test, threshold or run needed.

Verdict: proceed with the existing producer and ordinary/site preflight.


## folio-single-advance RESULT REVIEW (fresh folio_result_review, 2026-11-27)

Reviewer independently read plan/source, actual producer objects, complete
2112 normal/raw/control and2114 site report/receipts. All three jobs rc0;
guest launch/export0. Actual image/candidate mapping is object-0_13080.o /
object-0.o, both next_uptodate_folio. Source preserves advance/continue/null,
reference/lock and concurrent read ordering. Actual text1160->1120B is no
performance evidence. Original PC23/processed24 and candidate PC27/processed28
both reject-13 at xarray.h:1226 with ptr_xa_node invalid variable offset,
off48,var_off(0x0;0x1f8). Both non-native-sequence, untruncated, unambiguous,
syscall executed; ordinary controls also reject-13. Site one failure each,
100/103 pending,covered0; no pending-as-bug/proof claim. No candidate
publication/execution/timing; original BPF refusal is no Native build failure.

run status: valid / complete preflight
 tested hypothesis: inconclusive
 research value: dependency-only for build-gain experiment
 paper impact: RQ5 admission boundary; no RQ7 gain evidence
 next paper decision: retain refusal, no five-pair cohort/replay, continue
untried complete2085 paths; paper and admission rules unchanged.


## memcg-unit-shifts PLAN REVIEW (fresh memcg_plan_review, 2026-11-27)

Reviewer read actual unit mapping/helper/callers, candidate, full profile and
retained native/root/producer code. Units1/1024/PAGE_SIZE permit exact shift
conversion, retaining zero/minimum nonzero magnitude/sign. Found one concrete
arithmetic edge in the initial uncommitted draft: PAGE_SIZE is unsigned long
and Kbuild -fno-strict-overflow retains wrap semantics. Original mult_frac
converts abs(LONG_MIN) to unsigned for division; signed candidate shifts would
differ there. Applied the recommended (unsigned long)abs(val) cast in both
shift arms before committing; no check/input restriction was added. The
root's widened-int domain also has representable abs(INT_MIN).

Original bound BTF has4 arguments; original=True means field-fact inheritance,
not ABI adaptation (native_entry_abi defaultsFalse). Actual root/prototype/
binding/code changes remain unresolved, and ordinary verified cannot establish
runnable publication. Produce and inspect through the existing mechanism;
identical code, mismatch or refusal is retained as a finite dependency result.
No manual adapter or source contract is inferred.

Route review acknowledges six previous proposals with no kept full-Linux gain.
This new specific arithmetic code-generation hypothesis differs from prior
wrapper/control-flow proposals and has diagnostic value. Nine mixed-vCPU
samples do not land in the changed arithmetic, so effect evidence is weak and
no hotspot/gain prediction is justified. Frozen matched baseline/full Linux
workload/one five-pair cohort/original median rule remain fair and unchanged.
Verdict: proceed to existing producer with the two unsigned casts applied;
publication/timing eligibility remains unresolved until actual output.


### Named ABI omission repair follow-up (memcg_plan_review)

Reviewer found no blocking defect in the two-line/net0 experiment producer
repair: existing source-register-ABI removes metadata-only type witnesses,
keeps real function users, then uses existing DAE/argpromotion. No new check,
hand-written adapter, mode flag or test boilerplate. Global source_proposal
native_entry_abi default remainsFalse; this experiment's producer now forwards
True for its future proposals. This class repair is within functional
correctness scope for actual2118 four-to-three argument mismatch. Reviewer
required actual output inspection rather than assuming the option guarantees
compatibility.2123 now supplies matching argument types/order and changed
root output as recorded in analysis; ordinary/site and gain remain pending.


## memcg-unit-shifts RESULT REVIEW (fresh memcg_result_review, 2026-11-27)

Independent reviewer resolved archived2118 absolute symlinks to retained bound
bytes:1184B/3args,first pointee mem_cgroup_per_node448B.2123 rc0 actual root
1168B/4args matches original1224B types/order:mem_cgroup*1216B,bits32,enum,int.
This establishes observed entry-prototype correspondence, not all shared
layout/callback premises. Unsigned magnitude/zero/minimum-nonzero/sign and
unit shifts preserve the source arithmetic; actual target BPF replaces its
multiply path with variable right shift. Size reduction alone is no gain.

2126rc0/guestlaunch-export0, originalPC4/processed4 and candidatePC5/processed5
both reject-22 at memcontrol.c461, same array index minimum-2147483648 before
changed arithmetic. Ordinary controls match; native_sequence=true,untruncated,
unambiguous,syscall executed.2128rc0, each1failure,pending127/140,covered0.
No candidate publication/execution/timing or old cohort repetition.

run status: valid / complete preflight
 tested hypothesis: inconclusive
 research value: dependency-only for build-gain experiment
 paper impact: RQ5 admission boundary; no RQ7 gain evidence
 next paper decision: retain refusal and named ABI repair, no timing/replay;
paper and admission rules unchanged.


## clockevents full-Linux reuse PLAN REVIEW (fresh clockevents_reuse_plan_review)

No blocking defect.1510 original/candidate both verified,load/control0 and
untruncated; candidate siteOPEN46. Actual root has matching3-argument types,
clock_event_device256B and inspected field offsets. Source nested fallback
and short-circuit form preserve calls/force/device writes/returns.1533 was
one incomplete tools/lib/api pair; this is the first complete7.1.8vmlinux
comparison for this version, not a replay of that cohort. Reusing the admitted
version has independent supporting value over more weak source proposals.
Dry shows5pairs/no image build; both arms shellprepare syntaxpassed/execution
pending, correct nested scope/frozen baseline/original median-difference rule.
121 mixed samples mostly follow hardware write and do not attribute changed
fallback to the build. Keep IRQ/global routing, lack of entry-hit witness,
native_sequence and larger candidate text as interpretation limits. No new
producer/site replay/check/baseline/extra timing pair is needed.
Verdict: proceed with the one new full-Linux five-pair cohort as planned.
