# Full Linux kernel build agent loop

RQ7/RQ5. Coordinator12:41Z assigned profile -> behaviour-preserving C versions
-> existing producer/item19 -> scoped publication -> one five-pair cohort per
admitted version. The [plan](plan.md) fixes the method and keep rule before
new profile or candidate timing. First profile is pending; no version or gain
is claimed. The earlier P1 and block-completion records remain separate.

The fresh plan review found no blocker. Existing switch-prepare returned0
and generated shell syntax passed. Actual generated script includes the
linux-kernel workload, exact nested build cgroup and BUILD_START/END markers.
This is preparation only; the real profile and first proposed versions remain
pending. The profile uses existing code and builds no frozen image/toolchain.

## First profile submitted

Source/plan65038c261c was pushed before the new guest run. The selected job
is2049, request /workspaces/store/queue/job-2049/trials/1795783976219930790/request.json.
Queue workstream/group/command match VERIFY/kvm and the planned full-linux profile,
8GiB memory reference with12GiB inherited AS. The first-profile elapsed-time
anchor (actual queue start, including setup) is 2026-11-27T12:52:56.768135562Z.
Raw profile: /workspaces/store/trees/edit-loop-native/raw/usecase-applications/
20261127-verify-linux-kernel-agent-profile. This is an instrumented selection
run, not a timed candidate cohort or a repeat of coordinator1875. Candidate
selection awaits its actual hot-function sample distribution.

The existing37-version registry was read to avoid recycling its candidates;
notably the prior idmap/count1, current_time and counter changes remain
separate from this profile-guided full-kernel build loop.

## First profile2049: retained prefix, incomplete collection

The real full Linux build/ELF validation, guest launch/export and all five
recorded phase integrity checks completed0. The instrumented build took
426.469895524s; this is not a candidate timing result. BUILD_START/END span
429.990082876s in host serial-observed monotonic time.

The sampler returned after114.330880845s with3620 captured RIPs, far before
BUILD_END. It records incomplete_qmp_stream, sampling_valid=false and
collection_valid=false. The sample_rips wrapper catches transport exceptions
and this caller did not pass its optional diagnostics dictionary, so the
underlying exception is unavailable; no specific QMP timeout/disconnection
cause is invented. The full output/observer data is retained in profile-2049.

The captured prefix has1254 resolved image-kernel samples and2366 user/unknown
samples. hot-functions.csv gives each resolved symbol's share of all3620 and
of1254 resolved kernel samples, including idle. The actual observations
remain useful for exploratory candidate selection; they do not establish a
complete-build hot-path distribution. No validity flag is relabelled and no
extra profiling boot is substituted for this prefix.

The prominent task-callable function kernel_init_pages has106 samples
(2.928177% of all samples,8.452951% of resolved kernel samples). Interrupt/APIC
functions dominate several higher rows and are not assumed to belong to the
build's own task scope. Allocation/list paths also appear. Source/contract
inspection, followed by real scoped candidate execution and paired timing,
will establish whether selected versions help this build. Prior unroll4
zeroing was refused; any new zeroing proposal is a distinct implementation,
not a repetition of that candidate/cohort.

## Proposed versions from the retained prefix

page-zero-contiguous-bulk replaces kernel_init_pages (106 samples). Both
static allocator callers pass page and1<<order, a physically contiguous buddy
range. With frozen x86_64 direct mapping and KMAP_LOCAL/HIGHMEM/KASAN/KMSAN
disabled at compile time, the old helpers map directly to page_address and
clear_pages(addr,1). The proposed C uses the existing architecture
clear_pages(addr,numpages) once, preserving the KASAN disable/enable interval
and doing no writes for non-positive numpages. The original per-page loop
remains for other configurations. Same zero bytes over the same contiguous
range; fewer page-address/clear dispatches. No skipped initialization or new
runtime policy check. Architecture clear_pages already supports a range.

pcp-refill-count-branch replaces __rmqueue_pcplist (8 samples, an explicitly
lower-frequency allocation path). It preserves initial empty-list handling,
ALLOC_HIGHATOMIC return, refill, count updates, removal and check_new_pages
retry. Only the second empty-list read after refill becomes alloced==0.
The documented rmqueue_bulk implementation returns exactly the number added
to the initially empty, caller-protected list; the lock prevents intervening
list mutation. The old count update still precedes the return. This is a
contract-derived branch simplification, not a cache or an altered allocator.

Each is a new C definition, not the old kernel_init_pages unroll4 proposal
or a repeat of any kept version. Their existing-producer outputs and normal/
site verdicts are pending. Proposed source does not establish admission,
execution or benefit; every outcome will remain in versions.csv. The global
prewritten five-pair rule applies separately if a version is admitted.

Static plan follow-up found no semantic blocker within the declared allocator
contracts/configurations. Producers2051 (page-zero-contiguous-bulk, selected
trial1795785438931987907) and2052 (pcp-refill-count-branch, selected
trial1795785439932116862) were submitted after source8bd7ffd5ff. Both use the
existing prepare.py, heavy queue,8GiB memory reference/12GiB AS, and only their
one C component version. No new publication/timing has been submitted yet.

Both actual producers completed0:2051 in11.856s and2052 in14.929s, one
component entry each. Exact package/original ELF inputs, metadata, flat source,
frontend/lowering logs and queue resources are retained in producer-2051/2052.
This is production only, not verification or execution. Existing site replay
combines the four original/candidate requests in one6GiB guest, preserving
per-version baseline IDs and verdicts while avoiding duplicate replay boots.
No budget, verifier or site rule is changed.

## Ordinary/site results2053/2055

Replay2053 and host review2055 completed0; that means evidence was collected,
not that programs were admitted. Both proposed versions were refused before
publication or timing. Full raw, reports and precise per-program reasons are
retained in sites-2053; versions.csv keeps both proposals and unmeasured fields.

Bulk clear original/candidate both reject -22 at helper bpf_unspec#0 from
page_64.h's inline-assembly path (PC16/13;15/12 processed instructions).
PCP original rejects -22 at PC573 (nullable-pointer arithmetic), candidate
rejects -13 at PC97 (nullable zone dereference;93 processed instructions).
The standalone site policy retains the ordinary rejection for each; pending
premises are not erased. No trusted fallback, publication, execution witness
or performance cohort was used.

A new zeroing source version will express the same contiguous zero range with
C memset instead of architecture inline assembly. Its purpose is to avoid the
observed helper0 route using the existing compiler and Native memset provider.
It is a separate proposed version, not a rerun of either refused program or
a verifier/toolchain change. Admission and benefit remain unproved.

### page-zero-bulk-memset proposal

This separate version retains the reviewed direct-map/config guards, the
contiguous allocator range and KASAN interval, but expresses the same
positive-count byte range with standard C memset(addr,0,numpages*PAGE_SIZE).
The current image has a resident memset/__memset provider. This avoids the
source's architecture clear_pages inline-assembly expression; the actual
producer decides its lowering and resolution, and no acceptance is assumed.
There is no new helper implementation, state, grant, runtime check or provider
replacement. Other configurations keep the original per-page clearing loop.

Producer2057 for the C memset version was submitted from committed91527d3fa9.
Selected request /workspaces/store/queue/job-2057/trials/1795786008434416885/request.json
confirms VERIFY/heavy, existing prepare.py and the intended separate definition
directory/output. Memory reference8GiB/12GiB AS. This version still has no
ordinary/site verdict, publication or timed cohort at submission.

Producer2057 completed0 in12.892s, one component entry. The exact produced
package and metadata/logs are retained in producer-2057. This establishes
production only; actual memset lowering/binding and safety verdicts remain
the next ordinary/site observation.

Ordinary replay2058/review2059 completed0. The new C memset candidate is
verified (2077 processed instructions, last PC28, one body) and site OPEN
with0 failures/14 pending source/guard/write-set premises. Actual lowering
is a BPF store loop, native_sequence=false, rather than a Native memset call.
No unresolved claim is promoted to a proof. Its one five-pair plan and command
are written in page-zero-bulk-memset-cohort.md before timing; the competing
possibility is slower BPF per-byte clearing despite fewer page dispatches.

## First admitted version cohort2060

Plan/command/actual two-arm script preparations were committed and pushed
as c406ae10c7 before timing. Both generated scripts passed existing syntax
preparation; the dry matrix has exactly five pairs/ten arms and matched
build paths/settings. Selected queue request
/workspaces/store/queue/job-2060/trials/1795786465868964437/request.json
confirms VERIFY/kvm, the intended run-zero-memset-five.sh,8GiB reference and
12GiB inherited AS. This is the new version's sole cohort. Publication and
real execution tiers still require its guest receipts; queue start is not
a gain or a kept decision. The first profile anchor stays unchanged.

## Cohort2060 complete observations

All ten original arms completed0. The five paired candidate-minus-control
build differences are +6.780913666,+19.257882332,+1.201071659,+256.005291224,
+39.554124540s; median +19.257882332s. All five candidate receipts report
verified1/trusted0 and one linked/restored entry, publication/restoration
errors0. Builds/ELF/PG/client/recorded phase integrity statuses are0.
Independent result review is underway over the full retained raw data in
cohort-2060; the arithmetic does not meet the prewritten keep rule.

All five slower is descriptive, not a new gate. Host load/runqueue and peer
service p99 vary markedly and remain alongside every arm in windows.csv and
paired-differences.csv. This establishes the observed cohort outcome rather
than isolating a universal causal slowdown. The actual generated candidate
uses a one-qword store loop; per-byte loop overhead can outweigh bulk address
conversion savings. No kept gain has been observed in this new loop through
cohort completion15:56:34.534741690Z, +11017.767s after the first profile-job
anchor (setup included). That is an observed no-gain boundary, not a time to
first kept gain. No arm is repeated or dropped.

Independent result review confirms the raw differences, actual verified tier,
scoped build membership, five successful candidate publications/restorations
and all five phase checks per arm. Apply the prewritten rule once: WITHDRAW
page-zero-bulk-memset (median +19.257882332s). All bindings were restored.
The negative result and all rows remain; no retry or extra cell is added to
cohort2060. The record does not claim universal causal slowdown, complete
static equivalence, per-entry reach, or boot validation of the built kernel.
See cohort-2060/result-review.md for the fresh review's separate judgments.

## Grouped-store admission queue

Job 2069: selected `/workspaces/store/queue/job-2069/trials/1795795684594168638/request.json`; state `{"Running": {"enqueued_at": "2026-11-27T16:08:05.135186585Z", "start": "2026-11-27T16:08:05.367814159Z"}}`.

Command: `prlimit --as=12884901888 -- python3 -m verifier.tools.componentizer.effects.sites replay --config experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/page-zero-word8-site-config.json --tree /workspaces/store/trees/edit-loop-native --out /workspaces/store/trees/edit-loop-native/raw/agent-linux-word8-sites-20261127 --image native`.

Job 2070: selected `/workspaces/store/queue/job-2070/trials/1795795701706396480/request.json`; state `{"Stashed": {"enqueue_at": null}}`.

Command: `prlimit --as=8589934592 -- python3 -m verifier.tools.componentizer.effects.sites review --out /workspaces/store/trees/edit-loop-native/raw/agent-linux-word8-sites-20261127`.

No ordinary verdict/publication/build delta is claimed yet. The prior memset cohort remains complete and withdrawn; no repeat.

## page-zero-word8 ordinary/site result

2069/2070 completed rc0. Candidate normal verified,924 processed instructions,lastPC27,one body,native_sequence=false. Actual BPF PCs17-24 store eight adjacent qwords; pointer advances64. Original counterfactual remains helper0 rejection (-22 PC16),not a failure of the unchanged Native image. Site candidate OPEN,0 failures/32 pending source/BTF/guard/write-set premises; this is not complete equivalence proof. Existing report-only policy unchanged; no new gate,grant,helper or fallback. Full raw and per-program verdicts retained in sites-2069. A new version gets one original five-pair cohort;2060 is not repeated.

## Original grouped-store cohort2073 submitted

Both existing switch-prepare calls returned0/syntax passed; execution pending. Source/ordinary/site/cohort rule committed before timing. Selected request `/workspaces/store/queue/job-2073/trials/1795796006861250382/request.json`, VERIFY/kvm8GiB reference/12GiB AS; state at recording `{"Running": {"enqueued_at": "2026-11-27T16:13:27.308958068Z", "start": "2026-11-27T16:13:27.416706359Z"}}`. Command `prlimit --as=12884901888 -- sh experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/run-zero-word8-five.sh`. One original five-pair cohort,10 arms; same plan/settings/disk/scoped build and service peers. Actual publication/tier/scope,integrity,build delta and service tails must come from its original exported rows. No result or kept gain is claimed while running.

## Complete original word8 cohort2073

The original ten arms/five pairs completed rc0,queue end2026-11-27T17:16:30.906618572Z.
Raw nanosecond paired differences (candidate-control seconds):
-50.422339079,+8.745250251,+56.172458353,+7.360024626,-13.311101202;
median+7.360024626 => WITHDRAW by the prewritten rule,independent review pending.
All ten launch/build/ELF/validation/client/service returns and all five phase
integrity checks are0. Each candidate actually loads verified1/trusted0 and
publishes/restores one entry with0 errors/pipeline bugs; operation counters0
are not a zero-entry publication. Retained raw has scope/setup records.

Service p99ms control/candidate by pair:
nginx[302.26,7.53,7.53,7.70,7.66]/[105.36,8.05,12.69,207.84,7.60];
PostgreSQL[416.751,74.282,73.830,67.922,79.588]/[261.892,78.790,92.249,100.948,73.230].
Redis SET/GET tails are in windows.csv and versions.csv. Host load/runqueue
changes markedly after pair0: both of its builds exceed430s; later builds
are156-216s. Retain every row,including this environmental shift; no pair
dropped,no quiet-host run,and no universal causal slowdown claim. This is a
negative local keep decision,not a direct comparison against earlier memset
cohort2060 under different contention. First-profile anchor remains
2026-11-27T12:52:56.768135562Z; no new-loop kept gain through15814.138483010s
at this cohort end. This is an observed no-gain boundary,not time to a gain.
No replay or frozen image/kernel/toolchain compilation occurred.

Independent result review completed: cohort-2073/result-review.md. Withdrawal confirmed. Program-counts is0 with explicit direct-call counting limitation; successful binding/scope does not establish positive entry-hit counts. Next source screening found ___slab_alloc already refused in retained1745/1746 and without text binding; no duplicate producer/cohort proposed. The original profile remains incomplete and its transport exception was dropped by the caller; investigate that named observer defect before choosing weaker sampled targets.

## Corrective profile2085 dependency

Named dropped-diagnostic repair accdb9c6e6 connects existing sample_rips diagnostics to the profile report; Python syntax and existing dry path pass. No QMP timeout,retry,interval,budget or validity change. Selected request `/workspaces/store/queue/job-2085/trials/1795800188205801612/request.json`; state `{"Running": {"enqueued_at": "2026-11-27T17:23:08.646811604Z", "start": "2026-11-27T17:23:08.936191223Z"}}`; command `prlimit --as=12884901888 -- sh experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/run-profile-qmp-diagnostics.sh`,VERIFY/kvm8GiB reference/12GiB AS. This is diagnostic dependency work,not another timing cohort. Preserve2049 invalid prefix and both completed negative cohorts. Full requested hotspot profile is still unresolved pending actual exit/error and BUILD coverage. First-profile anchor unchanged.

## Corrective profile2085 complete; priority changed to item12

2085 rc0,build165.390365982s/ELF/validation0. Sampler covers166.90721645578742s and observed BUILD_END,1628rounds/6512RIPs,1595resolved kernel/4917user-or-unknown; sampling_valid/collection_validtrue. Existing diagnostics retained3.781842009s QMP observation and1.25940151s sampler CPU; no transport error this run,so original2049 cause remains unknown. Full raw/profile/hot-function shares retained in profile-2085; whole-vCPU/co-run attribution limit and instrumented-not-effect-estimate scope remain. Original2049 invalid prefix unchanged. Coordinator17:19/17:20Z directs item12 upstream memory-safety before/after fixes now,prior to any further agent-loop version; return to agent loop after it. No new version or timing cohort launched.

## Full-profile next source: zap-present-single-call

The original2085 complete BUILD window is reused without sampling again.
Native __zap_vma_range occupies4506B;20 sampled RIPs lie in it,16 at+0x498
(immediately after loading page->compound_head),2 at+0x783,1 at+0x936 and1
at+0xd0f. addr2line confirms nested zap_present_folio_ptes/zap_present_ptes/
zap_pte_range for the later offsets; +0x498 has only root/ld-temp metadata,
so source attribution there also uses the original instruction sequence.
These are all-vCPU co-run observations,not a count of build-only invocations.

The highest other symbols are not automatically better C targets: APIC IPI
samples include the ICR wait and post-MMIO sites;206 EOI samples are at+9
just after its hardware write;119/121 clockevents samples are at+0x63 after
WRMSR or the shutdown branch. Sampling skid/observation and hardware costs
remain possible. Old clockevents/slab/qspin/dlookup/PCP versions were read,
not reproduced. Both new-loop page-zero cohorts already withdrew.

Candidate source only merges the two zap_present_folio_ptes call sites in
the inline helper, selecting nr=1 or the original folio_pte_batch result.
Null-page and skipped-folio behavior, all locking/RCU/PTE ordering, dirty/
accessed/refcount/RSS/flush updates and return counts are preserved. The
containing root __zap_vma_range is the requested publication entry; changing
only an unused standalone inline-helper body would not test the hypothesis.
Reduced duplication/branches may help, but losing constant-one specialization
may generate identical or slower code. No benefit is claimed from the C diff.
The existing producer CLI dry0 records the root and mm/.memory.o.cmd recipe;
actual production, root-body/binding evidence and ordinary/site remain pending.

### Single-call producer2105

Selected2105/trial1795808327100708086 completedrc0 after sourcec28f737c27,
VERIFY/heavy8GiB reference/12GiB AS; available memory before submit20GiB.
Original and candidate each emit one __zap_vma_range entry, text_target=true,
tier auto. Both scope metadata include the changed inline zap_present_ptes
and its original call chain. The root component section differs: original
10976B, candidate11056B; no code-size reduction is established by the root
section. These are emitted BPF bytes before actual guest JIT, not runtime.
Original also has an outlined print_bad_page_map helper; candidate binding
and helper/import layout differ, so full-object size is not a standalone
causal performance metric. No identical-code timing is proposed.

Full producer/preparation/frontend/objects/source overlay/raw and queue
metadata are retained in producer-2105. The unchanged existing item19 replay
config requests the frozen-image original root and the actual candidate
package, same6144MiB/4CPU/4workers/60s/log15 verify-only path. It will not
attach or execute the unsafe candidate. Ordinary verdict/site remain unknown;
production does not establish admission, correctness or a build improvement.

### Single-call ordinary/site2108/2110 result

Selected2108/trial1795808500097187187 and report2110/
trial1795808535054721260 both completedrc0. Actual frozen-image original and
candidate root ordinary loads both reject -22, with unchanged-exporter
controls also -22. Original PC66/processed65 and candidate PC68/processed66
stop at unknown helper0, printed cpufeature.h:101. Both native_sequence=true;
logs are full/untruncated and submitted captures unambiguous. The retained
_static_cpu_has source uses asm goto/ALTERNATIVE_TERNARY. This refusal occurs
in the inlined page-table/CPU-feature path before the edited PTE cleanup
branch, not a fault in that source transformation or a performance result.
The original BPF counterfactual refusal does not mean the unchanged Native
image or build failed. No BPF candidate was attached, published or timed.

Site rows separately reject with one normal_verifier failure each and
1138/1060 pending correspondence obligations. Pending counts are not newly
proved source safety or actual independent bugs. The report is not an added
pipeline gate. Full guest archive/serial/logs/exact inputs/verdicts, producer
objects/source, normal controls and both queue receipts/resources are retained
in producer-2105 and sites-2108; the two raw outcome rows are in
zap-present-single-call-ordinary.csv. The planned five-pair cohort is not run
for this refused version, and no earlier cohort or diagnostic was repeated.

This proposal adds one concrete rejected root to the agent attempt, not a new
kept gain. The full-Linux loop now has five new source proposals: three
ordinary refusals and two complete five-pair withdrawals. The first profile
anchor remains2026-11-27T12:52:56.768135562Z; there is still no first-kept
completion time. Next source selection can use remaining complete-profile
paths without bypassing this unsupported asm expression or changing the
frozen image, verifier grants, workload, publication rule or paper.

Fresh independent RESULT REVIEW is appended in plan-review.md. It confirms
valid complete production/ordinary/site preflight, performance hypothesis
inconclusive, research value dependency-only for the gain experiment and an
RQ5 admission-boundary record. Root bytes grew80B rather than demonstrating
the proposed reduction; no runtime effect follows. Keep this version refused
before measurement and return to profile-guided selection without a replay.


## folio-single-advance production2111

Fresh plan review found no blocking defect; source/plan3f34ab39b5 pushed before
production. Job2111/trial1795809293582623963 completed0 through the original
single-component producer,4 compiler workers. Exact preparation, worker/raw,
queue resources and both actual object disassemblies retained in producer-2111.
One next_uptodate_folio entry is a text_target in the package; original image
maps it to object-0_13080.o. Actual component text shrinks1160 to1120B (145 to
140 BPF slots), and bytes differ; relocation tables64 to96B. Smaller text
alone is no runtime or admission result. No frozen-image build/publication/
timing occurred. Proceed with the unchanged item19 original/candidate normal
and site path; no independent gain result exists yet.


## folio-single-advance completed ordinary/site preflight2112/2114

The original single guest2112 completed0 with launch/export0; standalone site
report2114 also completed0. Original/candidate normal control both reject-13,
matching verbose ordinary observations. Original PC23/processed24 and candidate
PC27/processed28 reject the same variable-offset xa_node read in inlined
xa_entry, include/linux/xarray.h:1226: R4 ptr_xa_node, fixed offset48 and
variable offset(0x0;0x1f8). Both native_sequence=false, logs untruncated,
direct-load correspondence unambiguous and syscall executed. These are real
BPF admission refusals, not evidence that the unchanged Native image failed.

Site reports separately reject with one normal-verifier failure per side and
100/103 pending correspondence obligations, covered0. Pending is neither a
new defect count nor a safety proof. Full guest/raw/input mapping/normal logs,
review and job resources are retained in sites-2112; two ordinary rows are in
folio-single-advance-ordinary.csv. No publication, candidate function execution
or five-pair timing took place. Smaller text1160->1120B does not imply gain.
Fresh independent result review confirms a valid complete preflight,
performance inconclusive, dependency-only for RQ7 and an RQ5 admission-boundary
record. Keep this candidate refused without a replay or trusted fallback.
New full-Linux proposals now total6:4 ordinary refusals and2 completed five-pair
withdrawals. First anchor12:52:56.768135562Z unchanged; no first-kept gain.


## Source-route review before memcg-unit-shifts

The first profile anchor is12:52:56.768135562Z; by this continuation over7h
have elapsed without a kept full-Linux gain. Six new proposals produced four
ordinary refusals and two complete negative five-pair cohorts. The two valid
negative clearing results bound those C formulations on this workload; the
four refusals identify distinct admission boundaries. Neither type of result
establishes that more small source rewrites will improve the build. Hardware
IPI/EOI and userspace/unknown samples dominate the complete all-vCPU profile;
remaining low-share C paths have limited attribution and expected effect.

The next proposal has a direct arithmetic mechanism: the retained unit mapping
returns1/1024/PAGE_SIZE and Native code performs quotient/remainder multiply
operations for the sub-page cases. Expressing those cases as shifts may change
real BPF computation while preserving the original counter policy. This is a
new helper transformation in a profiled accounting root, distinct from the
prior lruvec wrapper and all six new-loop attempts. It is admitted for source
production/inspection as a dependency of the original RQ7 experiment, not as
an independent result or an assumed gain. Actual containing-root code and ABI
correspondence remain unresolved: original Native/BPF root has4 args whereas
source declares3. Standard original=True inherits field facts and does not
itself adapt ABI. A mismatched output would be a concrete dependency result;
ordinary verified alone would not establish runnable Native publication.
No rule, contract, check, measurement setting or frozen artifact changes.


## memcg-unit-shifts producer2118 and named ABI dependency

Producer2118/trial1795810519971581015 completed0 with one text_target, not an
admission or publication. Complete raw/preparation/resources and original/
candidate disassemblies are retained in producer-2118. Actual original root
text1224B has4 BTF arguments: pointer, __ebpfos_bits32, node_stat_item, int.
Candidate1184B has3: pointer, node_stat_item, int. Candidate instructions read
lruvec fields at-64/+136; original Native expects already-promoted memcg/
node-id arguments. The same symbol name does not make this a runnable
replacement. No ordinary/site guest, publication or timing is run on2118.

Named cause: this experiment prepare.py omitted the already-implemented
native_entry_abi path in source_proposal.prepare; original=True inherits
field facts only. The narrow repair forwards native_entry_abi=True to the
existing register-ABI/argpromotion mechanism and records that fact. No new
adapter, check, mode, compiler rule, contract or image build is introduced.
The corrected source proposal uses the same persistent out;2118 raw remains
in its committed archive. Reproduction is the actual3-vs4 BTF observation;
validation is one corrective producer run and inspection of actual root code/
prototype, followed by the existing item19 path if runnable. No timed cohort
has been consumed or repeated. ABI equality alone will not prove layout or
source equivalence; the ordinary/site limitations remain.


## Corrective producer2123 actual entry

On committed2e68d6b84b, producer2123/trial1795810746959130077 completed0.
The existing Native entry ABI path now emits one real mod_memcg_lruvec_state
text_target with four BTF args in the same order as original: mem_cgroup*
(pointee1216B), __ebpfos_bits32(4B), node_stat_item(4B), int(4B). Candidate
instructions consume r1/r2 as promoted memcg/node-id instead of the old2118
lruvec-64/+136 accesses; r3/r4 carry idx/value. Actual original/candidate root
text1224/1168B (153/146 BPF slots); changed bytes, no performance implication.
Source-registers report consumes873 source witnesses and2 definition witnesses;
its changed_functions list is empty, while the existing optimizer's argument
promotion yields the actual matching entry. This metadata list alone would
not have established ABI correspondence. Full actual objects/source/worker/
preparation/resources/disassembly retained in producer-2123, with defective
2118 retained separately. No image build, publication or timing occurred.

Matching these argument types/order does not prove all layout, callback or
source premises. Continue with the existing two-entry item19 ordinary/site
preflight, keeping the original image entry as control; no extra check/gate.


## memcg-unit-shifts completed preflight2126/2128

Existing normal guest2126 completed0,launch/export0. Both original/candidate
reject-22 in memcg_stats_index's array access at mm/memcontrol.c:461,
PC4/processed4 and PC5/processed5: value-2147483648 makes trusted_ptr pointer
out of bounds. This is verifier range uncertainty before the changed unit
arithmetic, not evidence that an actual negative index occurred in Linux.
Ordinary controls match-22, logs untruncated, direct-load mapping unambiguous,
syscall executed and native_sequence=true. The unchanged Native build did
not fail as a consequence of this BPF counterfactual refusal.

Standalone site2128 rc0 reports one normal-verifier failure per side,
pending127/140,covered0. These are open correspondence obligations, not
independent fault counts or a proof. Full raw/normal controls/input mapping/
review/resources retained in sites-2126 and two ordinary rows in
memcg-unit-shifts-ordinary.csv. No candidate publication/function execution
or timing occurred. Fresh independent result review confirms complete valid
preflight, performance inconclusive and dependency-only for the gain question.
The ABI correction is a real producer fix; matching root types/order is not
an all-layout or callback-safety proof. Further2118 metadata detail: its actual
first BTF pointee is mem_cgroup_per_node448B, whereas2123 and original use
mem_cgroup1216B. Archived2118 bytes remain intact despite absolute symlinks;
review resolved their included bound object, not the overwritten live path.
Actual shift arithmetic replaced the multiply path within the selected root,
but56B smaller text is no runtime effect. Retain this refusal with no replay,
trusted fallback or five-pair cohort. Seven new full-Linux proposals now have
five ordinary refusals and two complete negative cohorts; no first-kept gain.


## Reuse existing admitted clockevent version for first full-Linux cohort

After seven new-source attempts (five ordinary refusals/two complete negative
cohorts), reuse the retained1508/1510 clockevents-compact-fallback-r3 package.
It has no prior full-Linux timing group. Prior1533 is an incomplete single pair
on tools/lib/api, not a full kernel build. The current full Linux workload
is separately operator-assigned and existing runner has complete profiles/
cohorts; this comparison adds a different application question rather than
replaying1533 or maintainer idmap groups. Existing source stays unchanged.
Current original/candidate BTF both dev*256B,64-bit expiry,bool; actual text
656/1136B. Retained1510 both ordinary/controlverified0,untruncated,native_sequence;
sitecandidateOPEN46. No producer or normal/site replay is scheduled.

Fresh independent plan review found no blocking scientific/executability defect.
Actual CLI dry0 produces10arms/5pairs/image_buildFalse; both normal shell
switch-prepare commands syntaxpassed/executionpending. Matched full7.1.8
vmlinux workload,2GiB4CPU/host0-3,scope parent and nested child,services and
prewritten median(candidate-control build seconds)<0+integrity/pubrest rule
are unchanged. First pair is integrated preflight within the unique5pairs;
no extra timed pair. Preserve raw failures/tails/contention/pubrest/holder/
program-count limits. Hardware-dominated121 mixed profile samples, IRQ/init_mm
routing and lack of hit witness limit attribution; larger code proves no gain.
No timing/publication/new gain has happened at this preparation checkpoint.
