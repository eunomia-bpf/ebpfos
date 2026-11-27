# Agent-led full Linux kernel build optimization (VERIFY, 2026-11-27)

Coordinator12:41Z assigns this continuation to VERIFY as the coding agent.
RQ7 asks whether scoped kernel versions meet a real application's need; RQ5
asks what admits or refuses the versions. The tested question is whether
profile-guided, behaviour-preserving C versions of the build's actual kernel
hot paths reduce full Linux build time while preserving integrity and normal
publication/restoration. Positive results demonstrate a scoped agent change
on this workload; rejected/negative/inconclusive versions bound that attempt,
not the overall thesis. Role: supporting application evidence, with the first
kept real build improvement the target. Earlier1448 profiles were Linux tools/
lib/api, not the requested full kernel; coordinator1875 cohorts2011/2026/2048
already cover their version and are not repeated.

## Profile first

Reuse application_cases.py --profile-kernel, which delegates to the shared
profile_application and tools/kvm_guest/rip_sampler.py. One real guest profile
uses the existing Native image,2048MiB/fourvCPU, host CPUs0-3, and the official
linux-7.1.8 workload disk:
/workspaces/store/linux-build-workload-20261127/workload-data.ext4.
The installed guest toolchain runs the existing tinyconfig then make -j4
vmlinux recipe in the same writable overlay. No eBPFOS kernel, image, Native
or toolchain build occurs. The guest kernel build is the measured application.
The existing nginx/Redis/PostgreSQL peers keep their normal settings.

Sampling interval0.1s, all four vCPUs; start on BUILD_START, stop on BUILD_END
or the existing sampler's3600s observation budget. The budget is an observer
ceiling, not a benchmark duration. Preserve raw RIPs, runtime kallsyms,
image-based symbolization, observer timestamps/status/cost, build returncode/
ELF validation, guest output and host contention. Report each function's
samples/all-vCPU samples and samples/resolved kernel samples, with user/unknown
and idle samples explicit. This is a co-run guest profile, not PID-filtered
build attribution, and instrumented build time is not an effect estimate.
Select candidate functions using the observed ranking and their actual source
paths/semantics; do not presume service-dominated samples belong to the build.

Profile command from repository root:
python3 experiments/usecases/uc1-specialized/application_cases.py
 --tree /workspaces/store/trees/edit-loop-native --image native
 --run 20261127-verify-linux-kernel-agent-profile
 --switch-application build --scope-from-start --load-verified-tiers
 --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build
 --build-workload linux-kernel
 --build-data-disk /workspaces/store/linux-build-workload-20261127/workload-data.ext4
 --profile-kernel --duration 3600 --switch-diagnostic switch-run
Use tools.jobs --kvm --lane VERIFY,8GiB memory reference,12GiB inherited AS.
Raw: tree/raw/usecase-applications/20261127-verify-linux-kernel-agent-profile.

## Versions and decision rule before any candidate timing

For profile-selected top candidates, preserve C behaviour on all inputs.
Document the exact semantic argument, workload rationale and source delta.
Use the existing prepare.py single-component producer, keeping the frozen
image/kernel/toolchain and original source identity. Run the existing item19
ordinary/site provenance path on every proposed version. Record its real
verdict, open premises and refusal; no grant, contract or check is added.
Publish only admitted versions to the build's own matched cgroup, using the
1875 command form above with its package, no profiler/debugger in timing.

Each admitted version has one five-pair cohort, alternating control/candidate
order through the existing --switch-pairs5 implementation. The unchanged image
function is the control. Both variants use the same full guest build cgroup,
workload disk, guest memory/vCPUs, service peers and frozen benchmark settings.
Primary metric: build wall seconds. Keep when the median of five paired
candidate-minus-control build times is below0 and existing integrity and
publication/restoration checks pass. Preserve service p99/errors, all actual
integrity phases, host load/runqueue and failed/partial rows. No all-pairs,
percentage, quiet-host or zero-request-error condition is added. An incomplete
cohort stays incomplete; a rerun needs a named bug. A failed cell does not
justify dropping it. No repeat of coordinator1875/LLVM/npm cohorts.

Track each proposed version through source/producer/ordinary/site verdict,
published/refused status, five paired differences/decision, service tails and
integrity. Use the native queue's first profile job start as the elapsed-time
anchor to the first kept cohort completion (setup included); if there is no
kept gain, report the observed elapsed boundary rather than a fabricated time.
Commit/push each actual step. The existing experiment analysis/versions CSV
carry the results; paper draft, design and published coverage numbers stay.

## Full-profile continuation: zap-present-single-call

After fixed item12 results292a673a6e/f117ab6c5e, return to this retained RQ7/RQ5
loop. No repeat of2049/2085 or the two withdrawn clearing cohorts. Profile2085
is complete:6512 RIPs,1595 resolved kernel. __zap_vma_range has20 samples
(0.307125% all/1.253918% kernel),16 at Native+0x498 immediately after the
page->compound_head load in inlined zap_present_ptes. This is co-run evidence,
not PID attribution or a promise that shortening the body improves build time.

The strongest remaining source-level comparison is this task-context VMA
cleanup root, above next_uptodate_folio's9 samples. APIC/EOI hot PCs follow
MMIO/WRMSR and may include observation/interrupt effects; their counts are
not CPU cost measurements. clockevents/slab/qspin/dlookup/PCP already have
retained candidates/refusals; kernel clearing already has two complete
negative cohorts. Repeating those unchanged inputs adds no independent
answer. No new gate is inferred from that screening.

One candidate replaces only the inline zap_present_ptes C definition in
mm/memory.c. Keep the null-page path, should_zap_folio, large-folio predicate,
folio_pte_batch call and all side effects unchanged. Set nr=1, optionally
assign the original batch count, then use one zap_present_folio_ptes call
and return nr. For each original branch the callee arguments and ordering
are identical; no new accesses, checks, granularity, lock or lifetime rule.
Publish the containing __zap_vma_range root through existing --entry-function,
so its inlined helper actually changes. The frozen kernel source is not edited.

Hypothesis: joining the duplicate inlined call bodies reduces candidate
code/branch overhead sufficiently to reduce full build wall time. Countercase:
constant-nr specialization is beneficial and the merged form is identical or
slower. Both matter to this mechanism/workload boundary; no thesis rewrite.
This is supporting application evidence, not a new baseline or safety claim.
Use the unchanged image __zap_vma_range as the matched control. Upstream Linux
source is the semantic reference; existing plan's official tinyconfig/make-j4
vmlinux workload defines build wall seconds. No synthetic metric.

First fresh plan review, then existing single-component producer on
mm/.memory.o.cmd with --function zap_present_ptes --entry-function
__zap_vma_range. Actual emitted root must be inspected for the changed inline
body and binding, then original item19 ordinary/site preflight, not new tests.
Unchanged codegen or a refusal is retained rather than timed. If admitted,
one original five-pair cohort uses the same full-Linux path/placement/settings,
prewritten median(candidate-control build seconds)<0 plus existing integrity
and publication/restoration pass rule. Keep all service tails/contention and
failed rows. No threshold, quiet-host, repeated cohort, new check or tuning.
Actual package/commands/raw IDs will be recorded before their queued stages.
No produced version, admission, publication or improvement is claimed now.


## Full-profile continuation: folio-single-advance

RQ7: 按作用域的内核能满足真实需求吗？ RQ5: 哪些版本能安全放进来？准入漏掉什么？
Reuse complete2085: next_uptodate_folio has9/6512 samples (0.138206% all,
0.564263% resolved kernel); Native has this independent515B text entry at
0xffffffff81406660. Samples include all four vCPUs and service peers; they
do not establish build-only cost. Prior versions.csv has no candidate for
this function. This is the next untried task-context file-fault path after
__zap_vma_range's ordinary refusal, preferable to repeating known unsupported
roots or the two completed negative zeroing cohorts. APIC hardware hot PCs
do not identify a removable C computation. No external baseline is needed:
the unchanged frozen image is current practice and the matched control.

The candidate puts xas_next_entry at one loop head instead of one initial
call and one tail call, retaining one null exit. Each failed iteration,
including every continue, obtains exactly one next entry; a null return exits
without any folio access. xas_retry, xa_is_value, folio_try_get, the locked/
reload/uptodate/readahead predicates, trylock, mapping and i_size checks,
unlock and put retain their exact order. Successful return retains the same
reference and lock. The unchanged upstream iterator in xarray.h has an inline
fast path and slow xas_find fallback; joining its call sites may reduce BPF
body duplication. It may instead compile identically or be slower; no memory
read is hoisted, cached or combined, and no new check is added.

Tested hypothesis: this equivalent traversal restructuring lowers full Linux
build wall seconds after ordinary admission and build-cgroup publication.
Positive result adds scoped RQ7 evidence; complete negative result bounds this
transformation/workload; refusal or identical code leaves performance
inconclusive and informs source selection. Role: supporting application
evidence; source/producer/preflight alone are dependencies, not gain results.
The original producer, item19, workload and five-pair decision in this plan
apply unchanged. Keep iff median(candidate-control build seconds)<0 and
existing integrity/publication/restoration pass. Preserve all failures,
service tails and host contention. No timing if code is identical or refused;
no repeated cohort, trusted fallback, image build, new check or paper edit.

Command from repository root (queue --heavy --lane VERIFY,8GiB reference,
12GiB AS) after fresh plan review:
python3 experiments/usecases/uc2-agent-self-change/will-agent-20261124/prepare.py
 --tree /workspaces/store/trees/edit-loop-native
 --function next_uptodate_folio --source mm/filemap.c
 --recipe mm/.filemap.o.cmd
 --definitions experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/definitions-folio-single-advance
 --out /workspaces/store/trees/edit-loop-native/raw/agent-linux-folio-single-advance-20261127

Inspect the actual original/changed entry bytes, binding and producer output,
then use existing ordinary/site replay on this entry pair. Actual package and
queue request are retained before the next step. If admitted, use the existing
full-Linux same-path/same-placement five pairs. First-profile anchor remains
2026-11-27T12:52:56.768135562Z; no first-kept gain exists yet.


## Full-profile continuation: memcg-unit-shifts

RQ7 asks whether scoped kernel versions meet a real application's need; RQ5
asks what admits/refuses them. Complete2085 has9/6512 mod_memcg_lruvec_state
RIPs (0.138206% all/0.564263% resolved kernel). Native433B entry has samples
at+0x28(1),+0x49(2),+0x52(2),+0xef(4), in argument/stat updates or subsequent
rstat state, not directly in the proposed arithmetic. These mixed all-vCPU
observations justify screening a memory-accounting path, not build-only cost
attribution or an effect prediction. Previous lruvec-inline-state-wrapper
changed lruvec_stat_mod_folio wrapper expansion and was refused; it did not
change this unit conversion. No root/candidate or old timing is replayed.

The existing helper selects units1,1024,PAGE_SIZE; val0 or page-unit returns
val. For byte items mult_frac(abs(val),1,PAGE_SIZE) equals magnitude shifted
PAGE_SHIFT; for stack-KB items the1024 factor equals shifting PAGE_SHIFT-10.
Use (unsigned long)abs(val) as the shift operand: original mult_frac has
unsigned PAGE_SIZE denominator, so its divisions convert the magnitude to
unsigned too, including LONG_MIN under the kernel wrap-overflow flags.
Retain nonzero minimum magnitude1 and final sign. Replace the helper with
this direct switch/shifts; preserve all counter updates, preemption, RCU,
tracepoint, caller and callback order. No new data access, configuration,
policy parameter, sampling, branch condition on mutable state or check.
At this publication root val is int widened to long, so abs(INT_MIN) is
representable on the frozen64-bit platform. The original source helper and
source-native unit mapping are the semantic reference.

Hypothesis: express the same power-of-two units directly to eliminate the
general quotient/remainder multiply path and reduce full Linux build wall
seconds. Frozen Native disassembly has two imul operations in that conversion;
compiler may already optimize BPF or the accounting cost may be immaterial.
Positive result adds supporting scoped RQ7 evidence; complete negative result
bounds this transformation/workload; refusal/identical code is dependency-only
and performance-inconclusive. It does not test the paper's entire thesis.
This is a stronger remaining source hypothesis than tiny control-flow-only
rewrites or replaying unsupported roots/withdrawn zeroing variants; the actual
arithmetic can change without modifying workload/kernel policy. Native image
is the sole matched current-practice baseline; the same official full Linux
build wall seconds and existing five-pair rule apply.

Producer changes memcg_state_val_in_pages in mm/memcontrol.c and selects the
containing mod_memcg_lruvec_state entry, not an unused standalone helper.
Native disassembly has a four-register compiler-specialized root even though
source declares3 args. Inspect actual original/candidate BTF/binding/root
output. The standard producer original=True inherits original field facts;
it does not adapt the specialized Native ABI (native_entry_abi defaultsFalse).
Do not infer ABI compatibility from that option or an ordinary verified row.
Any actual mismatch is a producer/publication dependency, not a code-safety
verdict. No hand-written adapter, inferred contract or grant is introduced.
The existing source producer and item19 decide what they can emit/load.
If unchanged root code survives, retain it without timing. If refused, retain
full refusal without trusted fallback. Neither is a performance result.

Command after fresh independent PLAN REVIEW, queued heavy/VERIFY8GiB
reference/12GiB AS:
python3 experiments/usecases/uc2-agent-self-change/will-agent-20261124/prepare.py
 --tree /workspaces/store/trees/edit-loop-native
 --function memcg_state_val_in_pages --entry-function mod_memcg_lruvec_state
 --source mm/memcontrol.c --recipe mm/.memcontrol.o.cmd
 --definitions experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/definitions-memcg-unit-shifts
 --out /workspaces/store/trees/edit-loop-native/raw/agent-linux-memcg-unit-shifts-20261127
Then unchanged original/candidate item19 normal/site preflight, and only if
admitted the existing one five-pair full-Linux cohort, same scope/path/placement
and services. Keep iff median(candidate-control build seconds)<0 plus existing
integrity/pub-rest pass; all failed rows/service tails/contention retained.
No new check, image build, tuning, cohort rerun, paper or design edit.
First-profile anchor12:52:56.768135562Z remains; no first-kept gain yet.


### Named producer dependency2118

Actual2118 root has3 arguments while frozen original has4. It is retained,
not passed to a guest or publication. The existing experiment preparer now
forwards source_proposal.prepare(native_entry_abi=True), invoking its existing
source-register-abi/argpromotion path. This repairs a concrete omitted producer
operation, without a new compiler/loader check or mode flag. Same source and
persistent output are reprocessed once for this named defect; full2118 output
is retained in producer-2118 before replacement. The next queued production
validates actual root code/prototype mapping; success is not assumed from
selecting this option. Existing ordinary/site path and original one-cohort
rule remain; no timing has occurred. This changes executability, not the
hypothesis, workload, expected answer or keep rule.


## Reuse admitted clockevents-compact-fallback-r3 on the full Linux workload

RQ7 asks whether scoped kernel versions meet a real application's need;
RQ5 asks what admits/refuses them. Seven new C proposals yielded five ordinary
refusals and two complete negative cohorts. Reuse an already-produced/admitted
version before manufacturing further low-share rewrites: complete2085 has
121/6512 clockevents_program_event samples (1.858108% all/7.586207% kernel),
119 at Native+0x63 after WRMSR or on shutdown routing. These are mixed all-vCPU
observations, include hardware/sampling effects and do not establish build
attribution or removable software cost. They make this admitted timer path
worth reviewing against less-sampled untried task-context candidates.

Use existing clockevents-compact-fallback-r3 produced1508, ordinary verified
1510, site OPEN46. Its existing source rewrites the same nested min-delta
fallback using the same short-circuit calls, force behavior, device writes
and return values; no new source or policy is proposed. Retained package:
/workspaces/store/trees/edit-loop-native/raw/agent-clockevents_program_event-20261124/package.
Actual package object mtime2026-11-24T21:47:04.335163Z precedes1510/1533;
original current image entry object-0_7481.o and candidate share three BTF
arguments (device pointer,64-bit expiry,bool). Actual BPF text656/1136B;
larger candidate text does not predict improvement. Frozen image/base and
already-retained ordinary/site evidence are reused, not reproduced.

Prior1533 ran one pair on tools/lib/api using --build-workload linux and the
old compilation workload disk; both children ended incomplete after console
silence. Its publication observation was verified1/trusted0/linked1, but it
has no complete build/service/integrity result or target-hit witness. This
proposal does not rerun1533 or claim to repair its unnamed failure. The
operator's12:41 full-Linux task explicitly uses a different real application:
linux-7.1.8 tinyconfig+make-j4 vmlinux on the full Linux workload disk, with
the current matched nested build cgroup. No full-Linux cohort for this
version exists. This is one new workload comparison, not a new C proposal,
repeat of an existing full-Linux cohort, or repeat of coordinator idmap groups.

Hypothesis: the retained behaviour-preserving timer fallback version reduces
full Linux build wall time when published in the build's own scope. A
positive result adds supporting scoped RQ7 evidence; a complete negative result
bounds this source/workload; failed or unengaged execution is inconclusive.
Hardware cost, IRQ global/init_mm routing and service/task mixed attribution
can limit scope engagement. Preserve actual publication/holder/program counts;
direct-call run_cnt limitations remain, and no new hit gate or observer is
added. No timer interval, calibration, dispatch policy or workload is tuned.

Matched unchanged image is the sole current-practice baseline. Use exactly
one five-pair cohort on official full Linux workload, existing alternating
order,2048MiB/fourvCPU/host0-3, same services/scope/path/settings. Keep iff
median(candidate-control build wall seconds)<0 and existing integrity plus
publication/restoration pass. Preserve all service tails/errors/contention
and failed rows. No all-pairs, percentage, quiet-host, zero-error or confirmation
condition. The existing full-Linux completed cohorts/profile validate this
real runner path; the first scheduled pair is the integrated real preflight,
not an extra pair. All five original pairs run once unless a named bug.

After fresh PLAN REVIEW, use existing application_cases CLI dry/shell
preparation and queue the command below (VERIFY/kvm8GiB reference/12GiBAS):
python3 experiments/usecases/uc1-specialized/application_cases.py
 --tree /workspaces/store/trees/edit-loop-native --image native
 --run 20261127-verify-linux-agent-clockevents-reuse-five-pairs
 --switch-package /workspaces/store/trees/edit-loop-native/raw/agent-clockevents_program_event-20261124/package
 --switch-application build --scope-from-start --load-verified-tiers
 --build-cgroup-path /sys/fs/cgroup/case4-build/case4-build
 --build-workload linux-kernel
 --build-data-disk /workspaces/store/linux-build-workload-20261127/workload-data.ext4
 --switch-pairs 5 --switch-diagnostic switch-run

Retain exact package/input/old-admission references, actual command/preparation,
ten arm results and fresh result review in this experiment. Existing first
profile anchor12:52:56.768135562Z remains; no first-kept gain is claimed.
No producer/site replay, new checks/grants, image build, paper/design edit or
unrelated mechanism change is planned. Source reuse is pending review now.
