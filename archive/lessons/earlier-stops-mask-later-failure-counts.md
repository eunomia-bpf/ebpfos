# A smaller later failure count concealed earlier pipeline stops

A first-failure table records only the first stage reached by each function. A later failure cluster can shrink because more functions fail earlier or disappear from the cohort, even when the later obligation remains unresolved.

## What happened

The [October22 finite-recursion report/CSV](../../experiments/p-asm-files/finite-recursion-reach-20261022/analysis.md) removes the source-constant FSE call cycle in two compiler units and retains the actual terminating helper bodies. All 17 paired KVM roots leave recursion rejection and stop next at missing pointer-size information; complete closures remain 3,248 and admitted bodies 3,388. The 4,096 separate native/eBPF comparisons exercise generated compiler controls, not the still-refused Linux decompression bodies. This is a real compiler-stage improvement with zero whole-image admission gain. Raw: `results/p-finite-recursion-reach-20261022/`.

The October 5 whole I report at 9afc9116 compares missing-variable first failures 297 to 53 to three. It explicitly says the last drop is mostly an earlier frontier: of a306's 53 roots, 42 now stopped at extraction, six were absent, three still failed resolution and two reached verifier load. The two, get_next_ino and inode_init_always_gfp, resolved scoped VARs but rejected on an atomic-add instruction and field store. Ten roots associated with the other newly supplied names stopped at extraction. The report named write_ibpb as the extraction hub for 808 roots. Raw: results/i-native-btf-followup-20261005.tar.gz and results/r-unified-260-20261005.tar.gz. The later 7da5f012 unchanged-143-object guest control actually resolved the three remaining names but kept admission 22 to 22, without provider binding or execution. [Whole scoped-VAR follow-up](https://github.com/eunomia-bpf/ebpfos/blob/9afc9116/experiments/i-indirect/GLOBAL-VAR-BTF.md), [whole subsequent image control](https://github.com/eunomia-bpf/ebpfos/blob/7da5f012/experiments/i-indirect/GLOBAL-VAR-BTF.md).

## Root cause

The whole report identifies extraction censoring and changed cohorts, rather than treating every vanished resolution row as repaired code. Inference: subtracting first-failure category totals without per-function transitions confuses absence of an observation with completion of its obligation. This differs from [first emitted failure attribution](first-emitted-failure-attribution.md), where a parser chose the wrong diagnostic within one recorded failure. [Whole scoped-VAR follow-up](https://github.com/eunomia-bpf/ebpfos/blob/9afc9116/experiments/i-indirect/GLOBAL-VAR-BTF.md), [whole subsequent image control](https://github.com/eunomia-bpf/ebpfos/blob/7da5f012/experiments/i-indirect/GLOBAL-VAR-BTF.md).

## Options and trade-offs

A compact first-stage table is useful for prioritization but cannot measure a particular repair by itself. Per-root transition accounting plus unchanged-object controls costs report/guest work and distinguishes resolved, earlier-blocked, absent and later-rejected roots. Retaining every latent dependency is more work but supports complete closure accounting; guessing that unseen later barriers cleared inflates expected gain. Reporting recovery does not change Linux semantics, stock acceptance or runtime performance. Today's [Design Measurement and Compilation](../../docs/design.md) still needs every real body/dependency and actual stock verdicts. [Whole scoped-VAR follow-up](https://github.com/eunomia-bpf/ebpfos/blob/9afc9116/experiments/i-indirect/GLOBAL-VAR-BTF.md), [whole subsequent image control](https://github.com/eunomia-bpf/ebpfos/blob/7da5f012/experiments/i-indirect/GLOBAL-VAR-BTF.md).

## Decision and rule location

I preserved the censored rows and declined a causal admission gain from the category drop. [Design Measurement](../../docs/design.md), [measurement identity lesson](measurement-identity-drift.md) and [AGENTS.md execution evidence](../../AGENTS.md) own the present rule locations. The reporting distinction was retained correctly; resolving the complete source graph and obtaining stock admission remain **open**. [Whole scoped-VAR follow-up](https://github.com/eunomia-bpf/ebpfos/blob/9afc9116/experiments/i-indirect/GLOBAL-VAR-BTF.md), [whole subsequent image control](https://github.com/eunomia-bpf/ebpfos/blob/7da5f012/experiments/i-indirect/GLOBAL-VAR-BTF.md).

## Notice it early

For each root leaving a cluster, record whether it cleared that stage, stopped earlier, left the cohort or was not attempted. Compare the actual unchanged submitted objects when isolating a metadata change. Do not turn a lower category count into an admission, execution or performance delta. [Whole scoped-VAR follow-up](https://github.com/eunomia-bpf/ebpfos/blob/9afc9116/experiments/i-indirect/GLOBAL-VAR-BTF.md), [whole subsequent image control](https://github.com/eunomia-bpf/ebpfos/blob/7da5f012/experiments/i-indirect/GLOBAL-VAR-BTF.md).

The [self-IRET caller check/CSVs](../../experiments/p-asm-files/native-iret-callers-20261013.md)
clears seven PUSH compilation failures with the existing native-frame rule.
One original caller admits in KVM; two others reach libbpf's unsupported
`boot_cpu_data` extern section before the verifier starts. Their empty verifier
logs are object-opening failures, not zero-work admissions or verifier
rejections. Original source placement does not itself supply a typed native
export, so no binding, value or ownership is guessed. Four other callers retain
real compiled-dependency obligations. Raw full triplets and the comparable
seven compiler pairs remain in `results/p-native-iret-callers-20261013/`.

## Native eligibility conditions overlap, 2026-10-14

The [P boundary correction/CSV](../../experiments/p-asm-files/boundary-reasons-20261014.md)
finds that all 15 spelling-first alias refusals also lack exact BTF FUNC
prototypes. All 97 unavailable entries lack prototypes; 61 additionally lack
code. The bulk selector now retains every failed eligibility condition, so
renaming cannot be mistaken for completing the native binding. These counts
overlap and are not independent failure totals. Raw host diagnostics:
`results/p-boundary-reasons-20261014/`. The 5,009-row generic controls pass,
and the 1,480-request definition is byte-identical; no image, contract or
admission changes follow from this reporting correction.

## Uncut fixture stops before its loop, 2026-10-14

The [cache-enumeration prototype/CSVs](../../experiments/proto/archive/loops/cache-leaves-verified-steps/README.md) first checks an uncut control whose global record argument lacks the split form's NULL guard. It rejects nullable-record access after six processed instructions, which supplies no loop-complexity measurement. Adding the same guard exposes the unchanged 8,193-jump limit at 73,732 work. Regenerated split/native executable sections remain identical; their 1,212 passing KVM comparisons are retained, and only uncut admission is rerun. Raw `results/proto-cache-leaves-20261014-01/` and `-02/` preserve both terminal diagnostics. A faithful control needs the same fixture entry contract before its later failure can be compared.

The [October 14 ACPI name parser/CSVs](../../experiments/proto/archive/loops/acpi-name-length-verified-steps/analysis.md)
repeats the uncut NULL-contract mismatch: `-03/` stops at `mem_or_null` after5
processed instructions, while its cut forms already match864 compiled calls.
The guarded final `-05/` instead reaches8193 jumps at147430 processed
instructions. Native and admitted step/group executable/relocation sections
remain identical, but the controller now also checks the native stack-update
branch explicitly: its earlier normalization fault could be reset before
original-call error accounting. This observed check gap justifies a fresh
separate native/compiled pair, all432/864 comparisons and55360 pending records
passing. Both earlier refusals and completed pairs remain visible.

The October15 [NULL-use scope/CSVs](../../experiments/v-verifier/CHECKED-NULL-USES-20261015.md) catches a stronger masking bug: guarding a source call's intentional constant-NULL native argument creates an always-taken trap and makes four bodies appear admitted without preserving their live operations. Those four gains are withdrawn. The generic pass preserves these call/checker conflicts instead; corrected96 paired loads give33 advances,3 admissions and0 scoped losses. Allocator's constant-NULL argument retains its exact original ELF. Raw withdrawn-known-null-traps/ is retained.

The [fixed-array storage comparison/CSVs](../../experiments/u-imports/array-storage-20261015/analysis.md) distinguishes two removed layout-error instances from one compiler-stage advance and zero new admissions across the complete13-function storage group. __schedule still has four other storage obligations; init_idle compiles but its real KVM attempt stops at an inside-scheduler binding before any body check. Keep the remaining callee store rejection and all12 residual storage functions visible. Three paired admitted controls retain exact objects/tables; unchanged diagnostic source instructions and fewer error instances supply no runtime or closure credit.

The [native static-storage comparison/CSVs](../../experiments/u-imports/static-storage-20261015/analysis.md) advances two of12 scheduler storage functions without adding an admission. Exact native DWARF/ELF allocation descriptions expose a missing source write table (U) and a trusted-argument rejection (V); all three paired admitted controls stay exact. A function-local variable is not automatically an allocated object: computed/split debug locations and aliases refuse. The native `.bss` section also corrects an earlier freed-init classification. Count the two removed storage errors separately from the remaining ten storage functions, preserve the later failures, and compare both import-only IR arms when an existing per-CPU conversion is present.


## Scheduler record-word checks, 2026-10-16

The [record-field bounds prototype](../../experiments/proto/archive/typed-memory/sched-record-word-checks/README.md) adds19 checks in16 originals but only one admission: the matched hedge moves285→286/827, versus150 before inserted NULL/backedge/prototype bounds rules. Fresh before/after292 loads reproduce every previous control status. `__resched_curr`, `enqueue_pushable_task` and `enqueue_pushable_dl_task` pass their old variable-offset failure and next reject at a non-writable destination. The frozen writer compiler derives zero additional declarations in32 before/after diagnostics; both loading tables stay identical. This is progress at three first stops, not three additional safe bodies or permission to install a guessed write row. [Exact changed-body diagnostics](../../experiments/proto/archive/typed-memory/sched-record-word-checks/changed-bodies.csv) and [analysis](../../experiments/proto/archive/typed-memory/sched-record-word-checks/analysis.md) retain the scope; no scheduler body executes in this admission study.


The [memory-use NULL composition/CSVs](../../experiments/proto/archive/typed-memory/sched-memory-use-null-checks/README.md)
repeats that distinction with336 matched fresh KVM load attempts:42 new guards
in36 originals leave286/827 admitted,zero gains/losses. `set_cpus_allowed_common`
passes its nullable stored-value failure and next rejects an untrusted/expired
value; `sched_put_rd` passes its nullable atomic operand and next rejects the
callback function-pointer type. Neither NULL test supplies the next fact.
An `inactive_task_timer` register rename R9→R7 at the same offset−84 is not
an advance. All827 previous control statuses reproduce; the five intentional
NULL native callers retain their live calls and refusals. [Changed bodies](../../experiments/proto/archive/typed-memory/sched-memory-use-null-checks/changed-bodies.csv)
keep the exact new diagnostics, with no permission additions or source-body
execution.


The [101-record memory-use comparison/CSVs](../../experiments/proto/archive/typed-memory/sched-record-array-checks/analysis.md)
adds808 constant access copies at eight uses but leaves290/827 known admitted
bodies unchanged.104 fresh paired KVM attempts reproduce every earlier
control. cpupri_set passes its variable-offset failure and next refuses field
authority at type49995/offset40/size8; cpupri_init reaches a stored value that
is not a BTF pointer. Six writer diagnostics derive zero additional rows, so
no guessed declaration is installed. These are two first-stop advances, not
two admissions. The separately admitted read-only fixture prices selection
at1.17–4.24ns, without timing or executing either refused scheduler body.


The [producer-layout word checks/CSVs](../../experiments/proto/archive/typed-memory/sched-pointee-word-checks/analysis.md)
repeat the first-stop boundary:70 fresh paired KVM loads leave290/827 known
bodies unchanged. Eleven guards in six originals let select_task_rq_fair pass
its cpumask offset and reach a variable sched_domain tail offset168. That
advance supplies neither the flexible allocation extent nor admission.
All earlier control statuses reproduce; an already-admitted complete program
remains admitted. Twelve writer diagnostics derive no extra declarations.


## Independent native entry obligations, 2026-10-16

The [42-member scheduler entry audit](../../experiments/sc-static-calls/ENTRY-OBLIGATIONS-20261016.md) finds that all38 erased-context trace callbacks also lack a native entry trace site. The old planner stopped at emitted argument layout and hid that independent publication requirement. It now reports both obligations while preserving the original primary status and all44 paired acceptance decisions. The4 logic entries have trace sites and keep their extent stops. A context-contract repair alone must receive no predicted link gain; callback publication is a separate RT obligation. These are88 host comparisons of retained objects,not a KVM or admission result.

## Runtime compiler refusals hidden by the outer driver, 2026-10-17

The [RT scheduler ABI cut](../../experiments/rt-live/abi-frontier-analysis.md) replays all13 own-admitted ABI/emission refusals and finds the outer driver retaining only `emit:1` for structured nested failures. The original register report exposes cpupri_find's stale compiler_packet_remains gate; the already committed residual-packet exporter emits it, and separate native/normal/failure KVM links/restores359 functions (256 scheduler),+1. This is runtime intake credit,not a new source/verifier admission.

The generic driver now carries both the selected-root closure/dependency refusal and the register-export diagnosis when present. Seven host controls and a fresh13-root replay retain11 structured failures plus the existing explicit result-contract refusal,without changing decisions or accepted object/IR/authority bytes. The12 remaining compiler/native-entry obligations are not12 verifier rejections. A repeated host scratch's FileExistsError is retained as setup failure rather than folded into those counts. Existing AGENTS.md execution/safety rules remain the rule location; no new rule or verifier check is introduced.

RT's [native-entry logic readback](../../experiments/rt-live/pointee-logic-analysis.md) screens all8 logic roots in the77-root native-pointee class:7 emit andall7 reject inown KVM;two current stops are instead signed pointer-index bounds and a scalar user destination. The generic collector extracts the final checked global/instruction/native call separately from earlier static disassembly and prototype warnings;28 actual receipts and9 misleading-prefix/pre-body controls pass. Source-class membership and a different runtime recipe do not establish a causal gain. Linked364/261sched remains unchanged;no checker or budget is relaxed.


The [October18 final118-caller binding comparison/CSVs](../../experiments/p-asm-files/binding-census-20261018/analysis.md) applies the same landed catalog to all remaining eligible callers after the completed census. Configured source before/after gives0→14 complete admissions,advances69 missing-binding stops and loses0;171 actual receipts replay. Keep these same-recipe source deltas distinct from WK optimized-IR failures and keep74 runtime-target obligations:typed dispatch does not establish completeness of mutable or incoming callback targets. The verdict admitted field describes the own body;check load_verification==admitted as well before counting complete loads or offering an entry. Here16 own positives contain2 offset_bounds helper failures,so the source pipeline correctly offers14.

## Compiled-provider failure forwarding, 2026-10-19

The [RT pipe/allocation replay](../../experiments/rt-live/functional-provider-class-20261019-01-analysis.md) clears five actual source-interface refusals by matching BTF integral and Clang character debug encodings at unchanged width/signedness. All five joined graphs still fail stock load on later native interfaces or pointer/argument contracts; admissions stay12 and new links0. The orchestrator initially retained each old refused caller, masking the new graph stop behind an earlier native-call diagnosis. It now forwards a refused joined graph's actual verdict while retaining an admitted caller after a failed speculative join. The regression and fresh KVM replay preserve all prior admissions. A type-representation repair alone supplies no pointer trust or whole-component acceptance.

The [October19 memory-component replay](../../experiments/rt-live/memory-component-20261019-01-analysis.md)
first misread `failed to find BTF for extern ... section:-2` as missing kernel
BTF. Both actual native ELFs contain __vm_munmap;libbpf stops while locating the
BPF object's extern section,before kernel symbol resolution or verification.
Registering the original boundary requires fresh source classification too;
rechecking an old object retains its real refusal. A later whole-component
trial refuses an old mmap object's fixed BTF call ID on the new image and leaves
all bindings/history empty. Fresh per-version compilation then passes. Neither
an earlier open failure nor a stale-ID rejection is a verifier-body regression,
and neither can be repaired by relabeling the object current.


October19 [remaining source/layout class replay/CSVs](../../experiments/p-asm-files/entry-layout-remainder-20261019/analysis.md): refreshing all53 retained ABI refusals yields13 complete source loads,but12 then stop on pointer returns andthe sole emitted candidate fails its actual output extent. Six equal native-fallback windows contain zero compiled execution. Count13 later entry checks,not53 removed ABI obligations ornew linked functions;failed fresh-source codegen cannot establish passage through a later ABI audit.

## Uncatalogued later imports, 2026-10-19

The [RT memory-import cut/CSVs](../../experiments/rt-live/memory-imports-20261019-01-analysis.md)
finds that combining catalogued undefined symbols with libbpf's first error
reported seven imports while hiding two later uncatalogued trace functions.
The same emitted objects and image now report all nine by including actual
image code symbols. Both newly exposed names remain missing checked declarations;
data never becomes callable. Supplying the complete checked boundary admits
one original helper;the other still refuses pointer trust,and a larger source
graph refuses callbacks. Discovery,registration,admission and own-entry linking
remain separate outcomes;the new linked-name gain is zero.

The [RT parameter batch and CSV](../../experiments/rt-live/parameter-batches-20261020/analysis.md) initially tested a nonconstant `__szk` argument with stack-backed dynamic-buffer data, so Linux rejected the data before checking the size. Moving the payload to a map exposed a second earlier refusal: an unbounded size exceeded the buffer. Constraining that negative input to 1–8 bytes reaches the intended known-constant refusal while preserving the eight-byte buffer check. Keep the earlier logs and require the intended diagnostic; a generic program-load failure does not establish which argument contract was checked.

The [October20 owned-table evaluation/CSV](../../experiments/eval/witnessed-tables-20261020/analysis.md) retains a supplemental native validator that stopped on legitimate build_open_flags EAGAIN after accepting only success/EINVAL. Remove that unsupported error whitelist and record the actual source outcomes; a corrected KVM readback covers 4,224 cases including 144 EAGAIN returns. The earlier timings and original source are unchanged. A retry also retained its host-only reused-guest-label collision before a distinct transport label completed the readback. Neither fixture failure is a compiler/verifier rejection.

The October22 [RT directory source joins](../../experiments/rt-live/directory-mutation-source-batches-20261022/analysis.md) expose another stale frontier: a previously refused caller kept its earlier aggregate-codegen failure after its joined graph reached unresolved callback targets. Replace a refused caller’s diagnostic with the latest checked graph, including a compiler refusal; retain an admitted caller when attempted growth fails. Seventeen orchestration controls and the recorded KVM pipeline retain that distinction. No refused graph becomes a publication offer.

The [stable-fix binding replay/CSV](../../experiments/p-asm-files/change-bindings-20261024/analysis.md) separates the published image from a same-image selection control: the refreshed image admits two checked functions before import selection changes. Count the selector’s causal delta against that control (5→23 fixes reaching the verifier), and the complete tooling replay against the historical benchmark (3→23). Source-verdict receipts nest loader failures under verdict; reading only top-level reason loses their import requests.

The [stable-fix literal variadic replay/CSV](../../experiments/p-asm-files/change-variadic-20261024/analysis.md) clears five first-missing variadic names but advances only four functions to the verifier: check_mem_reg next stops at check_helper_mem_access. Retain that later import and all 17 refused nonconstant-pointer profiles. Seven exported entries and 12,288 synthetic KVM ABI pairs do not establish execution of the changed Linux bodies or full-image coverage.

The [record ABI replay/CSV](../../experiments/p-asm-files/change-record-abi-20261024/analysis.md) finds seven referenced providers behind four first-missing record names. The shared selector now expands the selected ABI class over all retained imports. Four additional verifier attempts include three generated-entry refusals before the changed bodies and one scoped checked retry; none adds an admission. Keep verifier attempts separate from body proofs and preserve the later failures.

The next stable-fix class was three calls without native entries. Retaining available source-only direct callees removes two missing-helper refusals, but one exposes perf_event_groups_insert and only the other reaches the generated-entry verifier (49→50 fixes, no new body admission). The third has no retained definition. Count actual complete-graph attempts and admissions separately from helper retention; neither an image symbol inventory nor copied source bodies supply pointer authority. Evidence: [source helper replay](../../experiments/p-asm-files/change-source-callees-20261024/analysis.md).

Three subsequent checked-declaration stops require source-formal ABI recovery: two native bodies have fewer physical arguments than their apparent C/BTF prototypes. Flag-only compiler ABI declarations can be re-exported from original bodies; projected argument contracts and aliases still refuse. The matched relink reaches three changed bodies (50→53 fixes), then scoped checks reveal two verifier refusals and one undefined-pointer compiler refusal. Keep direct emissions (72), checked emissions (48/49) and final ready products (71) distinct; admissions stay 2 direct/5 checked. [Evidence/CSV](../../experiments/p-asm-files/change-native-declarations-20261024/analysis.md).

The sized-format step first exported seven valid native entries but gained zero study bindings: extraction dropped an already present C variadic declaration prototype. Preserve that source metadata instead of inventing a prototype, then compare both registries with the rebuilt extractor; fixes reaching verification rise 53→54, admissions remain 2 direct/5 checked, and the new checked attempt refuses a nonconstant string. Keep the zero-gain run and the four valid/five rejected buffer shapes separately. [Evidence/CSV](../../experiments/p-asm-files/change-sized-format-20261024/analysis.md).

Two remaining nonliteral format sites are selects between fixed source literals. Validate both profiles and registered targets before lowering either, and preserve the original scalar condition/return value; freeze the scalar selector rather than introducing stronger branch undefinedness. Direct and recovered-GP KVM models retain one-call shared-state updates. The matched study reaches one more body (54→55 fixes), then scoped checks refuse a pointer bound; admissions stay 2 direct/5 checked. [Evidence/CSV](../../experiments/p-asm-files/change-finite-formats-20261024/analysis.md).

P’s October24 [const-extern replay/CSV](../../experiments/p-asm-files/change-constant-data-20261024/analysis.md) completes three missing scalar-only constant-array declarations from matching native BTF while retaining native constness, actual bounds and source instructions. Two functions emit and one reaches the verifier (55→56 fixes); the later snprintf import increases visible binding failures 4→5. The new root’s scoped retry still refuses a list_head bound. A separate source-body fallback for two missing-BTF trace imports exposes unresolved callbacks, yielding no emission or admission. Neither moving a refusal to an earlier compiler phase nor exposing another native import is an admission gain. Retained-IR and configured-C wrapper counts remain separate.

P’s October25 [native result-comparison replay/CSV](../../experiments/p-asm-files/change-result-predicates-20261025/analysis.md) moves the current configured-C snapshots from 53→54 load-time verifier attempts and 5→4 binding failures. The newly resolved allocator call exposes the generated entry’s unsized argument: changed-body checks remain 52 and scoped retries 50. The older retained-IR cut separately moves 56→57. Keep these source cuts and generated-entry attempts distinct from changed-body proofs; no new function admits. The shared CSV had also retained old compiler/image/selection/source paths beside later verdicts; its join now refreshes current replay inputs (or clears omitted ones), preserving the historical baseline and other lanes’ columns. Per-step deltas now use the supplied comparison rather than surviving from another step. Six report controls cover this repair.

The October27 [scope compiler-state repair/CSV](../experiments/compiler/p-verifier-scope-20261026/current-source/compiler-state-repair/results.csv) finds the same stale join in the pending full option comparison: changing compile status/stage retained before failure text and instruction counts. Reusing the existing paired-result reader corrects 400 cause fields across all functions: one new A stack failure, 329 stale C failure tags on compiled functions and seventy later C stops. Both complete frozen name lists and all 13,890 audited finite verifier outcomes remain unchanged; six new integration and 67 existing host controls pass without compiler/KVM runs. Saved receipt diagnostics, compiler availability, body proofs and final tiers remain separate; the reporting correction establishes no option gain or landing order.

The October26 [U wave08 table/CSVs](../../experiments/u-imports/wave08-20261026/analysis.md) previously left baseline preparation refusals pending when no load or compiler failure existed. Joining the 4,605 saved missing-callee receipts through the existing reader resolves 293 C before states, including eight later own admissions. Their before bodies remain not_checked with no verifier attempt; none becomes a verifier rejection or causal rule gain. Later completed loads supersede older preparation receipts. Six snapshot controls preserve that ordering and the separate compiler/preparation counts; all 17,777 preceding verdicts survive unchanged, with frozen option losses still explicit.

The [October27 V map-program controls/CSVs](../../experiments/v-linking/map-program-execution-20261027/analysis.md) retain two earlier API-fixture stops before the intended observations: removing a null branch left an unreachable return block, producing EINVAL with zero processed instructions; after shortening that negative fixture, reusing map-update attributes for deletion produced EINVAL before the missing-key path ran. A nine-instruction nullable control and fresh zero-initialized delete attributes reach the intended checks: nullable and out-of-bounds map-value accesses each reject with EACCES after seven processed instructions, while the positive fixture processes ten. The unchanged one-million-instruction limit is recorded. These are API controls, not Linux-source admissions. Raw attempts and their separate outcomes remain in results/v-map-program-execution-20261027/ and [the attempt CSV](../../experiments/v-linking/map-program-execution-20261027/workload-attempts.csv).
