# LK component linker status (2026-10-06)


## Preserve alias semantics and imported boundaries (2026-10-06)

The C++ linker now discards native `noalias` return summaries on definitions
and calls when resolving a replaceable import. A same-BTF provider can return
an existing argument instead of fresh allocation storage. Previously both
source and actual U-cut callers executed the replacement but ignored its
write through that alias: **six wrong results per mode**. Current results
match all twelve replacements; six native-only allocator results stay
unchanged. **30 paired host comparisons**, current-only 18, unchanged caches
and emitted BTF prototypes pass. Returned/non-NULL and member-retry controls
also pass. The host aggregate invokes the regression; no full aggregate rerun
is claimed. No kernel, verifier, authority or source-body rewrite.

The regression exposed a second bypass: a provider definition with section
`.text` replaces its declaration's function metadata, letting the old
`--caller-context-retry` make that pending component import static. Current
retry checks the contract on the incoming call and refuses it. Ordinary
member `middle` still retries; program roots and typed exports remain
protected. Collection/refusal and dependency/SCC tests pass. The actual
9acf/981 M3 plan remains byte-identical before/after: 323 uniquely assigned,
241 ambiguous, 417 unassigned, 107 component candidates; 5,221 accepted image
bindings, 5,705 other refusals, 19,189 counted-native candidates, 13 cyclic
SCCs. These are planning counts, not admissions or executed bindings.

Four-vCPU canonical **Linux 7.1.8 #2**, LLVM **18.1.3**, libbpf **v1.8**,
flags **0**, image
`85214f724cd247f6d1e7665d8f42b52f6cd7faf15d18febbee9b6833ca157dae`:
stock verification rejects the ordinary global `middle` pointer result
(**106 us**). A linkage-only middle retry exposes the imported global
pointer result (**96 us**), which is deliberately retained. Both objects
have one program/four source functions; actual BTF policies **global/static
4/0 and 3/1**, including one global program root. Copies four,
**duplication 1.0**, **scope pairs 0**. **0 programs loaded / 0 functions
admitted / no execution**. The earlier raw global trial also rejected (344
us); all failures remain. The late provider is an ordinary diagnostic link,
not an installed L1 import, so no dynamic-composition result is credited.

**Programs loaded 0 / admitted functions 0 / intra- and cross-component call
costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0.** R separately
reports 23 clean running/26 bound on its completed 1,020/e8e round; these
changes were not measured in that run. Its current largest precise cluster
is native permission (293); no ELF-open/BTF-resolution barrier remains there.
General non-sleepable L1 import emission/full linked publication remain open.
Raw `results/lk-import-noalias-20261006.tar.gz` and
`results/lk-import-noalias-boundary-20261006.tar.gz`; own completed scratch
removed after archiving. No deleted producer restored or called. LK adds no
global memory lock, queue or cap; existing LK locks only protect reused output.

## Keep optimized private signatures accurate in emitted BTF (2026-10-05)

The C++ return-ABI pass now ties its generated result pointer to the actual
SSA argument, retaining its exact producer DI type and name. The linker’s
late finalizer renumbers private parameters after LLVM dead-argument
elimination from whole-value descriptions. It also applies before return
packing when elimination already ran; the existing wide-frame test exposed
and now covers a conflicting formal number in that ordering. Missing,
fragmented or contradictory descriptions remain unresolved, and externally
linked contracts are untouched. This changes debug metadata only: the four
paired variants have identical executable section bytes, and the full
non-debug LLVM modules match. No native authority or verifier change.

The regression exercises real I native cutting, return packing, full O2,
existing ABI debug visibility and component finalization. Actual binary BTF
now describes `lk_scope_use` and `lk_rcu_use` with their one surviving result
pointer; the old producer/finalizer leave two arguments, one unnamed. Either
partial fix is insufficient. Negative controls, both LLVM debug
representations, repeated ELF equality and unchanged cached source pass.
Current-only replay passes. Existing import-BTF and ABI-debug controls pass;
wide typed frames pass **200,000 host native differential inputs**. The host
aggregate invokes the new regression; a full aggregate rerun is not claimed.
Initial build, invalid negative-control and wide-frame failures are retained.

Four-vCPU canonical Linux **7.1.8 #1**, image
`ff8b34365e7fd70d80f91bef107bd89c498350fdb9c80420bdbb3e9aae776439`,
LLVM **18.1.3**, libbpf **v1.8**, flags **0**: **2 loaded programs / 6 admitted
fixture functions**, verification **370 + 311 us**, load wall **7,001,196 ns**.
Actual function info retains **2 global entries / 4 static ordinary members**,
6 copies, **duplication 1.0**, **2 joined pairs**. Admission only on this image
(`CONFIG_NET=n`). The old optimized object also loads two programs after
libbpf discards invalid optional BTF (`-EINVAL`), then the inventory harness
fails because function info is absent. Its six source functions are not
credited as a measured BTF inventory; this establishes no admission gain.

Unchanged four-vCPU Linux **7.1.8-00303-g48cdc9785170 #108**, image
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`:
**2 loaded / 6 admitted fixtures / 48 CPU 0–3 comparisons / 96 counted native
transitions** from the actual shared array (type 2). Verification **840 + 331
us**, load wall **7,832,980 ns**. These are test-run fixtures, not native
BusyBox substitutions or performance measurements.

**Programs loaded 2 per positive run / admitted fixture functions 6 /
intra- and cross-component costs unmeasured / linked BusyBox composed 0 /
BusyBox gain 0.** C++ membership/import/SCC planning remains implemented;
general non-sleepable L1 import emission and full linked publication remain
open. No new unified BusyBox count is claimed. Raw
`results/lk-parameter-debug-20261005.tar.gz`; own completed scratch archived
and removed. No retired Python producer restored or called.

## Retain paired-scope placement through native address binding (2026-10-05)

C++ scope placement now reads an exact `direct-native` inventory when the
constant callee address matches the supplied symbol table. The linker and
standalone inventory use the same rule. Native-address conversion previously
hid explicit stock preempt/RCU effects: the retained old linker reports zero
joined pairs and promotes both opener members to global. The updated linker
reports **two pairs**, with **two global / two static ordinary members** and
two global entries. Already-cut replay and report-on/off controls pass;
missing/mismatching identities emit no pairs, inputs stay unchanged, typed
unmatched boundaries remain global, and CFG/recursion, direct-import,
contract/refusal and collection/SCC controls pass. The existing aggregate
scope test includes these controls; a full aggregate run is not claimed.

Calls, counters and bodies stay intact. Downstream I fault lowering already
makes all four ordinary members private, so **old/new final counted ELFs are
byte-identical**, SHA-256
`d0f95cc4a399ba702db0e2b87d5de0468da6dfe39616e08507bb878811814a24`.
Their actual BTF is **two global entries / four static members**, six copies
per object, **duplication 1.0**. This is placement evidence, not a general
synchronization proof. New BTF native-context pair wrappers are not modeled
by this analysis. No verifier, authority or kernel changes were made.

Four-vCPU canonical Linux **7.1.8 #1**, image
`ff8b34365e7fd70d80f91bef107bd89c498350fdb9c80420bdbb3e9aae776439`,
LLVM **18.1.3**, libbpf **v1.8**, flags **0**, admits the counted object:
**2 programs / 6 fixture functions**, verification **435 + 275 us**, load
wall **11,133,235 ns**. Its ordinary uncounted control admits 2/6, verification
107 + 98 us. The unmatched entry still rejects `BPF_EXIT instruction in main
prog cannot be used inside bpf_preempt_disable-ed region` (49 us). Total
4 loaded / 6 unique fixture functions; admission only, canonical `CONFIG_NET=n`.

On unchanged four-vCPU Linux **7.1.8-00303-g48cdc9785170 #108**, image
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
each identical counted object passes **48 CPU 0–3 comparisons / 96 native
transitions** from the actual shared array map (type 2). Together: **4 loaded
programs / 6 unique admitted fixture functions / 96 comparisons**. Final
verification is **752 + 409 us** for current and **492 + 511 us** for old;
load walls **10,232,280 / 6,739,110 ns**. TSC watchdog warnings remain, and
these observations establish no timing improvement.

Initial failures are retained: direct aggregate-return codegen fails;
full-O2 argument elimination leaves an invalid BTF parameter, libbpf discards
optional BTF and the inventory harness aborts after load returns success.
The valid diagnostic uses existing C++ return packing and ABI description,
with local LLVM simplification retaining arguments; R's unified compiler is
unchanged. The first counter-reader trial incorrectly assumes a per-CPU map
and refuses the actual shared array after 48 comparisons. Its corrected
reader handles the actual map type. The diagnostic now prints the load result
before inventory inspection, so an aborted inspection retains that evidence.

**Programs loaded 4 / admitted fixture functions 6 / per-call costs unmeasured /
linked BusyBox composed 0 / BusyBox gain 0.** Each compared component is 2/6;
there is no admission gain because final objects are identical. R's separate
18-clean/1,062 array round is unchanged; no linked unified round on the newer
1,008-function canonical set is established. General non-sleepable L1 import
emission/full component publication remain open. Raw
`results/lk-scope-binding-20261005.tar.gz`; completed LK scratch removed after
archiving. No retired generator restored or called.

## Preserve resolved components through U native binding (2026-10-05)

U's C++ `u-bound-imports` pass now leaves declarations marked
`ebpfos.component.import` to the component entry backend. Its binding-table
rule and separate IPI effect rule both honor that classification. Native-only
imports retain their existing lowering. No function body, calling ABI, BTF
type version, kernel permission or verifier rule changes.

The real cut/dispatch pipeline exposed a second override after I's fix:
U's explicit pass and its automatic optimization callback each rename
component `b` to a native kfunc and restore `.ksyms`. Each produces **six
wrong replacement results and six uncounted native calls**; the native
transition map counts only the other native branch. Current lowering passes
all **48 comparisons** across those two modes, with six counted native calls
and zero misbound calls per mode. With the original 24 mixed-table controls,
this is **120 before/after host comparisons**; current-only replay passes 72.
Real C/LLVM/BTF IPI controls preserve the selected component and retain the
native-only effect. ABI/address/BTF negatives and direct import controls
pass; source caches and emitted BTF prototypes stay unchanged. The extended
test joins the host aggregate without claiming a complete aggregate rerun.

On canonical four-vCPU Linux **7.1.8 #24**, image
`c90d0c1b490b5b23bff0d3926226ff92d992ae3201f95b0f26e884345c622c48`,
libbpf **v1.8**, flags **0**, the old binding lets the all-pending object open
as native kfuncs, then load fails **`bpf_ebpfos_import_b: not found in kernel
or module BTFs`**, rc **-22**. Current binding refuses that unresolved object
at open (**extern `b` has no BTF extern section, -2**). Both load **0 programs /
0 admitted functions**, with no execution or verifier-time measurement.
Both raw guest logs, including the current expected failed guest exit, remain.

An ordinary late-provider oracle after the current U pass loads in four-vCPU
Linux **7.1.8-00303-g48cdc9785170 #108**, image
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
LLVM **18.1.3**, libbpf **v1.8**, flags **0**: **1 program / 4 fixture functions /
global 4, static 0 / copies 4 / duplication 1.0 / scope joins 0**; **24 CPU
0–3 comparisons**, verification **408 us**, load wall **1,711,310 ns**.
This is an in-program oracle, not an installed dynamic L1 import or native
BusyBox substitution. No performance improvement is established.

**Programs loaded 1 / admitted fixture functions 4 / intra- and cross-component
costs unmeasured / linked composed count 0 / BusyBox gain 0.** R's separate
array run remains **18 clean running / 21 bound of 1,062**. General
non-sleepable L1 import emission/full linked publication remain open.
Raw `results/lk-bound-import-20261005.tar.gz`; own completed outputs archived
and temporary build directories removed. No deleted producer restored/called.

## Resolve component candidates through typed callback dispatch (2026-10-05)

The C++ linker now resolves manifest imports named in callback inventories,
including mixed local/component/native tables. It checks each component
candidate's actual call ABI and native identity, preserves runtime pointer
selection and the complete inventory, and carries its BTF/type-version
contract through metadata-only declaration removal. I's C++ dispatch emits
pending typed component calls with that contract and an empty section;
native alternatives keep their transition counter. No member body is copied
into a call site, native authority granted, or unresolved import installed.

The previous linker refuses the real U-cut fixture's component callback.
The previous I dispatch, given the newly annotated cut, lets a legacy export
map substitute unrelated local member `a` for checked import `b`: **six
wrong results**. Current dispatch preserves the contract despite those legacy
maps. **24 bounded host comparisons** pass over local, replaced component,
native and unknown targets, with exactly **six counted native transitions**.
Missing identity, changed scalar ABI and stale manifest BTF still refuse.
Cached units and all four emitted BTF prototypes stay unchanged. An actual
all-pending ELF refuses libbpf open (`-2`), rather than becoming native kfunc
calls. Existing direct imports, provider availability, collection/SCC planning,
72 local/mixed callback comparisons and 8,004 wide/narrow/static callback
comparisons pass. The new test joins the host aggregate; no full aggregate
rerun is claimed. No deleted producer was restored or invoked.

Four-vCPU KVM on canonical Linux **7.1.8 #24**, image
`c90d0c1b490b5b23bff0d3926226ff92d992ae3201f95b0f26e884345c622c48`,
LLVM **18.1.3**, libbpf **v1.8**, flags **0**, admits the late-provider oracle:
**1 program / 4 functions / global 4, static 0 / four member copies /
duplication 1.0 / scope joins 0**; verification **218 us**, load wall
**6,187,875 ns**. Test execution returns **-524 / ENOTSUPP**: the canonical
`CONFIG_NET=n` build uses the stock syscall test-run stub. The failed guest
logs are retained (first verification 174 us; diagnostic repeat 220 us), and
the diagnostic runner now prints the actual invocation error.

The identical object on existing Linux
**7.1.8-00303-g48cdc9785170 #108**, image
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`,
with `CONFIG_NET=y`, passes **24 comparisons across CPU 0–3**, verification
**253 us**, load wall **1,529,360 ns**, same admission and linkage counts.
Providers were linked after dispatch/optimization as ordinary in-program
oracles. This is neither L1 dynamic binding nor native BusyBox substitution.

**Programs loaded 1 / admitted fixture functions 4 / intra- and cross-component
costs unmeasured / linked composed count 0 / BusyBox gain 0.** R's separate
completed array count remains **18 clean running / 21 bound of 1,062**;
U's separate exact dd9 1,009-root provider-bound result is **17 clean running /
20 bound**, using per-importer static copies. General non-sleepable L1 import
emission, full linked publication and shared-member placement measurement
remain open. Handoff for R/U/I/M3/S is committed below; raw
`results/lk-indirect-import-20261005.tar.gz`. Completed own outputs archived
and temporary build directories removed, retaining the active linker variant.

## Preserve nullable replacement results (2026-10-05)

C++ import linking now drops inferred result `nonnull`, alignment,
dereferenceable and dereferenceable-or-null attributes on ordinary functions
and call sites when a component import resolves. Intrinsics and native-only
modules keep their original facts; bodies, calling ABIs and BTF/type-version
contracts remain unchanged. A native provider always returned a global
object. Replacing it with a same-signature nullable provider retained all
eight calls but folded the caller's NULL check to **0**, including five NULL
results. Both source-module and real U-cut controls reproduce this defect.
Clearing only `nonnull` fails a real leaf-only LLVM Attributor control:
`dereferenceable(8)` lets downstream LLVM infer non-NULL again. The complete
fix preserves all eight source comparisons and provider calls in each form.

Before/after controls pass **56 bounded host comparisons**; current-only
replay passes 32. Native-only behavior, cached inputs and actual emitted BTF
prototypes stay unchanged. Existing returned-argument, memory-effect,
collection/type refusal and dependency/SCC controls pass. The new test is
wired into the host aggregate; its invocation and shell syntax are checked,
without claiming another complete aggregate run. No retired producer is used.

The refreshed M3 manifest and matching canonical 636e BTF/cohort resolve in
C++: **990 cohort / 324 uniquely assigned / 243 ambiguous / 423 unassigned /
107 selected candidates**; **5,221 bindings / 5,705 refusals / 19,188 counted-
native candidates / 13 cyclic SCCs**. All 5,221 resolved contracts match the
image; unresolved/ambiguous contracts remain refused. The added step-scope
spin-lock/unlock imports remain native candidates. These are static plans,
not availability, authority, loaded programs or measured native transitions.

Real four-vCPU KVM on canonical Linux **7.1.8 #24**, image
`c90d0c1b490b5b23bff0d3926226ff92d992ae3201f95b0f26e884345c622c48`,
LLVM **18.1.3**, libbpf **v1.8**, flags **0** rejects the ordinary late-provider
fixture: **global `middle` return value not void or scalar**, verification
**83 us**, load wall **61,516,776 ns**. Making only that member static exposes
the same global return rejection at `imported`: **85 us**, **16,855,123 ns**.
The linker correctly refuses a static retry of that pending import boundary.
No boundary marker, pointer type, body, verification rule or budget is changed.
Planned policies are global/static **4/0** and **3/1**, four source copies,
duplication **1.0**, split-scope joins **0**; neither form is admitted or run.

**Programs loaded 0 / admitted functions 0 / intra- and cross-component costs
unmeasured / linked composed count 0 / BusyBox gain 0.** R's newly completed
separate array run reports **18 clean running / 21 bound of 1,062**; its raw
`results/r-unified-array-20261005.tar.gz` confirms 2,739 compiled calls and
zero fallbacks. It uses the preceding array pin, not canonical 990. General
non-sleepable L1 import emission and full linked publication remain open;
the available BPF executor-call service is sleepable and uses the executor
frame ABI. The complete frozen `cut:_raw_read_lock` group still has its
recorded actual `get_fs_type` layout refusal. Raw
`results/lk-import-results-20261005.tar.gz`; completed own evidence archived
and temporary outputs removed, retaining the active C++ linker build.

## Preserve replacement results and producer parameters (2026-10-05)

C++ import extraction now clears inferred `returned` parameter attributes
alongside native memory-effect summaries, on both functions and call sites.
A native identity callee made LLVM infer that an intermediate member returns
its argument. After a same-signature provider replacement, downstream O2 kept
the six effectful calls but folded the caller's comparison to the old result:
**1 instead of 0**. The updated linker returns **0 for all six inputs**. U's
native-cut path already removed this summary and remains correct; native-only
imports retain their valid summaries. No function body or ABI is rewritten.

The fixture also exposed duplicate formal-parameter debug metadata in the
subprogram finalizer: O0 producers kept named parameters in debug intrinsics,
outside `retainedNodes`. Synthesizing `arg0` beside the original variable
crashed LLVM 18 DWARF code generation. The C++ finalizer now retains the
producer's variables from intrinsics and records before adding missing names.
Updated host/BPF artifacts retain full debug information. Actual emitted BTF
prototypes match native BTF; both debug representations emit identical ELF,
and repeated finalization is identical. Only the old host oracle strips debug
to expose its wrong result despite the recorded compiler crash.

Before/after controls pass **30 bounded host comparisons**; current-only replay
passes 18. Source and cached units remain unchanged. Existing memory-effect,
extern-BTF, caller-context, MC-private-helper and collection contract/load-order
controls pass. Deleted Python generators remain absent and unused.

Four-vCPU KVM on unchanged Linux **7.1.8-00303-g48cdc9785170 #108**, LLVM
**18.1.3**, libbpf **v1.8**, flags **0** loads **1 program / 4 fixture functions /
global 4, static 0 / copies 4 / duplication 1.0 / split-scope joins 0** and
passes **24 comparisons**. Verification **255 us**; load wall **1,175,910 ns**.
The replacement fixture provider is linked after optimization as an ordinary
in-program oracle. This is neither installed L1 dynamic binding nor a linked
BusyBox cohort publication.

**Programs loaded 1 / admitted fixture functions 4 / intra- and cross-component
costs unmeasured / linked composed count 0 / BusyBox gain 0.** R's separate
latest completed dd9 round remains **16 clean running / 18 bound of 1,009**;
the current canonical pin has **990** executed functions and no composed run.
General L1 import emission/full linked publication and shared-member placement
measurement remain open. The complete recorded `cut:_raw_read_lock` group
still refuses the actual `get_fs_type` layout mismatch; no refusal is bypassed.
Raw `results/lk-import-returned-20261005.tar.gz`; own completed results archived
and temporary outputs removed, retaining one active linker build.

## Check the signature's actual BTF records (2026-10-05)

Object contract checking now follows the BTF type IDs referenced by each
function signature. Previously, any different same-tag record anywhere in the
linked object made the function's version unknown. Separate C translation
units can legitimately use the same tag with different layouts; the contract
must check the referenced record. This C++ rule retains M3's exact hashes,
manifest/image comparisons and shared-type checks. It neither selects a record
by matching the desired hash nor changes, removes or renames BTF/ELF records.
Several differently versioned records of one name within a signature still
refuse. No code body, linkage or verifier semantics change.

Real Clang separate-unit controls reproduce the old export and import
refusals. Both now pass with an unrelated different record retained. Changing
the referenced export/import layout still refuses even when the correct
record remains elsewhere; a stale manifest refuses too. ELF and cached IR
stay unchanged. Existing linked-export and component-collection controls pass,
including actual import prototypes/versions, dependency order and SCC plans.
These are contracts, not installed L1 bindings or verifier admissions.

The complete recorded 6dff `cut:_raw_read_lock` ELF has three
`file_system_type` records with two hashes. The referenced layout still does
not match its pinned-image contract. The new check correctly refuses
**`get_fs_type: changed or missing layout: file_system_type`** rather than
the former unknown-version message. Callback and nested pointer records have
FWD-versus-STRUCT differences; they remain visible, and no layout mismatch is
ignored. Planned counts remain **3 exports / global 2, static 1 / copies 5 /
duplication 1.67 / scope joins 0**; kernel-group programs loaded/admitted **0**.

The four-vCPU #108 stock verifier independently rejects the positive-contract
fixture's global `typed` function: **`R1 invalid mem access 'mem_or_null'`**,
verification **197 us**, load wall **1,444,560 ns**, flags **0**, libbpf **v1.8**,
LLVM **18.1.3**. The original C helper dereferences its pointer without a null
guard; independent global verification loses the caller's non-null stack
fact. No source rewrite, retry, admission or execution is claimed here.
**Programs loaded 0 / admitted functions 0 / intra- and cross-component costs
unmeasured / linked composed count 0 / BusyBox gain 0**. R's separate original
6dff count stays **16 clean running / 19 bound of 994**. General L1 import
emission, full linked publication and measured shared-member placement remain
open. Raw `results/lk-export-layout-20261005.tar.gz`; own completed results
archived and temporary outputs removed, retaining one active build variant.

## Preserve native scope facts after early binding (2026-10-05)

The complete recorded `cut:_raw_read_lock` build exposed an ordering defect:
native global binding changes `.data..percpu` to `.ksyms` while preserving
`ebpfos.native.section`. General GS lowering consumed that fact, but the
preemption classifier and linker scope inventory read only the new section.
Both now use the same C++ source-section reader. Existing exact asm matching
and stock verification stay unchanged; no new instruction forms are accepted.
The runtime compiler snapshot includes the header, with older revisions still
replayable. No deleted Python producer was restored or used.

With only this machine-pass change to R's frozen 6dff recipe, the real group
clears its prior `{@cce}` / `{rsp}` codegen failure. It then refuses at export
contract checking: **`get_fs_type: unknown interface type version`**. No object
is retained, loaded or published. Planned counts remain **3 exports / global
2, static 1 / 5 copies / duplication 1.67 / scope joins 0**. This corrects
the earlier attribution to missing P instruction forms: the observed assembly
failure came from losing the storage convention during early binding.

A real native-asm test fixture reproduces the old early-binding failure.
Updated early/repeated binding and late binding produce identical executable
sections. Scope inventory preserves both effects, and C++ linking joins **1
split preemption pair**. Ordinary storage and a different symbol still fail
codegen; source caches stay unchanged. Both frozen and current committed
compiler forms pass these controls; existing per-CPU and scope-policy controls
and runtime pin tests also pass. Initial fixture setup and test-import failures
are retained alongside corrected runs.

Four-vCPU KVM on unchanged Linux **7.1.8-00303-g48cdc9785170 #108**, LLVM
**18.1.3**, libbpf **v1.8**, flags **0** admits **1 program / 3 fixture source
functions / global 1, static 2 / 3 copies / duplication 1.0** and passes **24
CPU 0–3 comparisons**. Verification **517 us**; load wall time **7,129,650 ns**.
These are fixture executions, not Linux substitution or a BusyBox gain.

**Programs loaded 1 / admitted fixture functions 3 (BusyBox gain 0) / intra-
and cross-component costs unmeasured / linked composed count 0.** No new
comparison with S's historical 13.4–14.1 ns and 141–149 ns costs. R's separate
original 6dff run remains **16 clean running / 19 bound of 994**; this step
does not change that count. General L1 import emission, full linked publication
and measured shared-member placement remain open. Raw results:
`results/lk-preempt-binding-20261005.tar.gz`; completed own outputs archived
and temporary builds removed, retaining one active variant.

## Cut groups can precede per-function admission (2026-10-05)

C++ `--derive-cut-components --cut-selection compiled` now groups unassigned
compiler-emitted functions even when their independent entry has not passed
verification. The default remains `admitted`. The planner uses R's explicit
`compiler_emitted` evidence rather than inferring an object from a failure
stage; failed compiler-side links remain excluded. Existing M3 assignments
stay boundaries, and derived groups record their selection basis. Neither
grouping nor a per-function verdict is linked admission or ownership proof.
Member policy remains global where independently accepted, otherwise a
measured static caller-context retry; this selection mode changes no body,
linkage, verifier rule or budget. Python only forwards the choice and reports.

Recorded **6dff** coverage, its committed M3 manifest (`ecc148e6`), exact image
BTF and cached units: admitted-only fallback gives **15 singleton groups /
15 members**; compiled selection gives **154 groups / 330 members**, including
28 groups with several members (largest **121**). Per-function counts remain
**751 emitted / 19 admitted of 994** in both plans. These are grouping
attempts, not 330 admissions or a fresh dd9f run. The diagnostic graph keeps
its full structure, including that large group; no verifier limit is raised.

A real C++ native-cut fixture has two syscall entries calling a shared array
reader. With stock verdicts pending, admitted selection creates no group;
compiled selection joins all three source functions and restores both direct
member calls, leaving the caches unchanged. Its existing two syscall entries
are a diagnostic subset, not publication of all three manifest exports.
Stock independent global verification rejects `picked` with **`R2 unbounded
memory access`**, **139 us**. The actual log drives the existing thin retry
adapter and C++ linkage operation. Four-vCPU stock KVM then admits **2
programs / 3 fixture functions / global 2, static 1 / 4 member copies /
duplication 1.33** and passes **48 CPU 0–3 comparisons**.
Executable `.text` and `syscall` sections remain byte-identical across the
global/static objects; only linkage and its BTF/debug representation change.
Verification is **94+124=218 us**; load wall time **1,544,580 ns**.
Scope pairs joined **0**.
This is fixture subprogram execution, not native Linux substitution. Compiler
LLVM **18.1.3**, libbpf **v1.8**, flags **0**, unchanged existing Linux
**7.1.8-00303-g48cdc9785170 #108**; no new kernel build.

The complete real `cut:_raw_read_lock` group contains `_raw_read_lock`,
`_raw_read_unlock`, `get_fs_type`: **3 entries / global 2, static 1 / 5 planned
copies / duplication 1.67 / scope joins 0 / pending component imports 0**.
Building its recorded R typed-export form with unavailable outside providers
on counted native paths fails ordinary `llc` on retained x86 `{@cce}` and
`{rsp}` constraints in `_raw_read_unlock`. Raw compiler output and the crash
stack are preserved. No object remains or stock admission is claimed. The
early-binding section defect identified and corrected above caused this
failure; independent per-function codegen success does not imply linked success.

**Programs loaded 2 / admitted fixture functions 3 (BusyBox gain 0) /
intra- and cross-component costs unmeasured / linked composed count 0.**
R's separate completed 6dff result stays **19 bound / 17 exercised / 16 clean
running of 994**. No fresh cost comparison against S's historical 13.4–14.1 ns
in-program call or 141–149 ns native boundary. General L1 import emission,
full linked publication and measured shared-member placement remain open.
Plan, cut, retained-graph, caller-context and adapter controls pass. Raw
`results/lk-compiled-cut-20261005.tar.gz`; one build variant reused, obsolete
own compiler snapshots removed, completed outputs removed and results archived.
Removed Python producers remain absent and unused.

## Available providers are selected in C++ (2026-10-05)

Manifest exports describe prospective boundaries; they do not mean every
provider exists in a compiled collection. `link --provider-components FILE`
now resolves imports only against the supplied component IDs. An empty file
leaves outside calls as native candidates requiring U's counted transition
and normal authority checks. M3 ownership remains unchanged. Available
ambiguous exports, mismatched BTF prototypes/type versions and actual missing
provider objects still refuse; a failed available contract never falls back
to native. Omitting the option retains the full-manifest diagnostic. Build,
cohort and collection-run Python adapters forward this input without selecting
members, parsing source/IR or generating code. No removed producer was restored
or invoked. This is availability planning, not installed L1 bindings.

Real C++ cut/dispatch controls execute six host source comparisons and observe
**12 counted native transitions** when no providers are available. Selecting
one provider preserves its pending component edge and the other counted native
edge; two available export owners refuse. Actual Clang ELF/BTF collection
controls require the represented selected provider object, check its binary
contract and order it before the caller. Native-only objects require no
component dependency. Existing plan, cohort, actual cut, linked BTF and
collection controls pass. These host checks establish no stock admission.

Current **dc7d / 992-function** matching-image planning records **324 unique /
242 ambiguous / 426 unassigned / 107 candidate components**. The default
full-manifest diagnostic retains **5,221 checked bindings / 5,705 refusals /
19,186 native candidates / 13 cyclic SCCs**. Empty provider selection produces
**0 component bindings / 30,112 native candidates / 0 component cycles** with
identical membership. Those are full-manifest candidate counts, not loaded or
authorized imports, and the removed component edges imply no admission gain.

The real cached **6dff** `struct:prev_cputime` component builds in R's frozen
typed-export form with the committed late helper finalizer: **one entry, one
global member, zero static members, planned duplication 1.0, zero scope joins**.
Its two availability settings produce identical ELF objects (no represented
component imports). Four-vCPU KVM on R's actual 6dff instrumented runtime image
stock-rejects it with **`R3 type=scalar expected=fp`**, verification **1,236 us**,
load wall time **59,959,969 ns**. This cached component diagnostic is not a fresh
dc7d composed run and makes no improvement claim over the per-function census.

**Programs loaded 0 / admitted functions 0 / intra- and cross-component call
costs unmeasured / linked composed count 0 / BusyBox gain 0.** R's separate
completed 6dff round remains **19 admitted and bound / 17 exercised / 16 clean
running of 994**. No fresh comparison to S's historical **13.4–14.1 ns**
in-program call or **141–149 ns** native boundary was performed. General L1
import emission, full linked publication and measured shared-member placement
remain open. Raw logs, small fixture objects and cached component diagnostic:
`results/lk-provider-availability-20261005.tar.gz`. Own build variant reused;
completed outputs removed and raw results compressed.


## Caller-context retry is a C++ linkage operation (2026-10-05)

The remaining `retry-policy.py` inspected LLVM text, regenerated member lists,
and invoked the deleted ELF normalizer. Its code-producing path is replaced
by `link --caller-context-retry MEMBER --input lowered.bc --out retry.bc`.
C++ changes one existing global `.text` member's LLVM and BTF linkage to
static, preserving the executable bodies, source prototype, data, other
members and native imports. Program roots, imports, already-static functions
and marked typed publication boundaries refuse. The adapter only reads stock
verifier logs and C++ layout reports and invokes C++/LLVM; no source/IR text
parsing, assembly rewrite, ELF repair or deleted generator dependency remains.
Original bitcode is preserved. Failed feedback reruns clear prior objects and
success reports. A requested retry remains unadmitted until stock loading.

The real feedback control uses a source fixture with two entries calling one
shared array-reading member with known indices. Stock independent global
verification rejects that member with **`R2 unbounded memory access`** because
its argument has no caller range. The C++ retry preserves that range through
static caller-context verification. Native host comparisons, binary BTF and
ELF checks confirm unchanged prototypes and **byte-identical executable
sections**. The actual adapter's object exactly matches the direct C++ retry.
Program-root and typed-boundary retries refuse; measured/trace census,
contracts, cut/collection ordering and stale-result controls still pass.
The native host DSO comparison initially needed local constant binding
(`-Bsymbolic`); its failed diagnostic invocation is retained.

Real **four-vCPU / 3-GiB KVM**, existing Linux **7.1.8-00303-g48cdc9785170 #108**,
LLVM **18.1.3**, guest libbpf **v1.8**, original syscall program type and
flags **0**: global object **0 programs loaded / 0 admitted**, verification
**97 us** at the first rejection. The retry loads **2 programs / 3 unique
fixture functions / global 2, static 1 / 4 actual copies / duplication 1.33**
and passes **48 result comparisons on CPUs 0–3**, verification **93+73=166 us**.
Load wall time **1,211,190 ns** is one diagnostic sample, not a per-call cost.
Scope joins **0**. There is no L1 publication or native Linux substitution.

**Per-call costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0**.
R's separate completed c775 run remains **16 clean running / 19 bound of
1,009**; this fixture is not a matching-image cohort improvement. General L1
import emission/full linked publication and shared dynamic-entry costs remain
open. Raw controls, paired objects/small bitcode, actual stock feedback and
both guest consoles: `results/lk-caller-context-cpp-20261005.tar.gz`. Image SHA
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
Obsolete own artifacts removed before building, one LK variant reused,
completed outputs removed and results compressed. Kernel/verifier unchanged;
removed Python producers neither restored nor called.


## Cohort orchestration uses the C++ planner (2026-10-05)

The remaining `cohort.py` computed member ownership and cut groups in Python,
then invoked the superseded route generator. It now forwards manifest,
measured coverage or an execution-set table, actual image BTF and optional cut
units to `link.cpp`. The old generated-route `--run` path and its source-text
helper test are removed. C++ performs membership, typed/versioned import
resolution, retained-member discovery and dependency/SCC order. Existing
C++ build and collection-admission drivers remain the execution paths.

New `link --cohort TSV` requires only a function column and marks coverage
**not measured**. It never infers compilation or admission from a BusyBox
trace, including a table with old measurement-looking columns. `--coverage`
continues to report actual per-function census facts. The adapter recomputes
its plan and removes previous success artifacts when a rerun fails.

Host execution with current matching **20261005-39fdd90f8** M3 manifest/BTF
and canonical trace reports **981 functions / 323 uniquely assigned /
242 ambiguous / 416 unassigned / 107 selected candidate components**. This
agrees with M3's 565 assigned including 242 ambiguous. Full manifest planning
resolves **5,221 bindings**, preserves **5,705 refusals** (4,107 ambiguous
export owners), and reports 13 cyclic SCC schedules. All resolved bindings
pass binary image checks; planning neither registers nor installs them.
These full-graph counts are not cohort admissions or linked runtime calls.

C++ builds with LLVM/Clang **18.1.3** and stock host libbpf. The real adapter,
measured/trace accounting, stale-output, typed/version contract, actual cut
member and compiled-collection controls pass. An initial image-test command
used an unsupported output option; the corrected control passes and the
invocation failure is recorded. No removed producer restored or called.
No codegen, verifier, L1 binding or kernel change occurs in this step.

**Programs loaded 0 / admitted functions 0 / per-call costs unmeasured /
linked BusyBox composed 0 / gain 0**. Global/static member placement and
scope joins are unmeasured here. No KVM run is claimed for this planning
change. R's separate completed c775 round remains **16 clean running /
19 bound of 1,009**, on a different pin. General L1 import emission and
full linked BusyBox publication remain open. Raw host plans, controls and
commands: `results/lk-cohort-cpp-20261005.tar.gz`. Existing LK build variant
reused; completed results compressed; no new image or large IR retained.

Current toolchain: C++ source-IR component extraction, manifest resolution and
global/static member selection. Stock verifier semantics are unchanged. The
older generated-route/ftrace measurements remain historical diagnostics after
`bf36c005` / `c2f61029`. Current C++ builds and L1 admission diagnostics follow;
the full linked cohort remains unfinished.

## Unified recipe retains compiler-private helper symbols (2026-10-05)

R's completed c775 end-to-end report has one link failure: `cputime_adjust`,
where libbpf returns `-4005` while relocating calls. Its object contains P's
private MC division helper instructions without an ELF FUNC at that target.
The component build already runs LK's source-level C++ finalizer, but the
prepared unified per-function recipe did not. Preparation now snapshots and
builds that same plugin/header and invokes it last, after map finalization and
before native entry ABI validation/codegen. No product code is generated or
rewritten by Python, and no emitted ELF is repaired.

A real cached-unit replay using R's frozen c775 compiler recipe reproduces
the recorded baseline **ELF exactly** (SHA-256
`c2ba0d62253387eb0eb3209902c3013c43b37550c319359d23a95f372486086a`).
Finalization adds local `p.lift.div64` and static lowered-ABI BTF while leaving
the `.text` and `fentry/cputime_adjust` executable sections **byte-for-byte
unchanged**. Source cache unchanged. All **15 frozen compiler plugins** build
through preparation; six orchestration controls and the idempotent MC helper
symbol/BTF control pass. The replay using the freshly prepared plugin matches
the exact object already loaded in the guest.

Real **four-vCPU / 3-GiB KVM** on R's matching c775 native image, Linux
**7.1.8 #1**, LLVM **18.1.3**, guest libbpf **v1.8**, component flags **1024**,
confirms the original relocation failure. The finalized object clears that
barrier and the stock verifier rejects **`R3 type=scalar expected=fp`**, followed
by **`Caller passes invalid args into func#1 ('ebpfos_function_entry')`**.
Verification time **5,182 us**; final load wall time **9,505,059 ns** is one
diagnostic sample. No program is admitted, invoked or published. The private
helper remains caller-context/static; source/global entry policy is unchanged.
No scope pairs are joined by this per-function diagnostic.

**Programs loaded 0 / admitted functions 0 / per-call costs unmeasured /
linked BusyBox composed 0 / BusyBox gain 0**. R's completed count remains
**16 clean running / 19 bound / 17 exercised of 1,009**. This removes the one
observed link barrier; it does not fix the larger native-permission or pointer
clusters. General L1 import emission and full linked publication remain open.

Raw `results/lk-unified-subprograms-20261005.tar.gz` retains both exact objects,
compiler/configuration logs, executable-byte comparison, fresh preparation and
controls, and the matching-image guest console/commands/hash. Image SHA-256:
`182a3e9a3359f254540456d05a26ae58e734f57cd43dcca5b6182046cf1e08d5`.
Existing R image/caches reused read-only; completed LK host/guest build outputs
removed and results compressed. R's pre-existing preparation default-mode hunk
is left unstaged. No removed producer restored/called or verifier/kernel change.

## Shared private bodies coalesce across entry caches (2026-10-05)

Two real U cut units retain the same helper whose image address lacks native
FUNC BTF. The previous C++ linker fails with `helper: symbol multiply defined`.
Assembly now compares those retained definitions with LLVM's function comparator
in the destination symbol/type space, then keeps one equivalent body. Existing
ABI, source layout and mutable-state checks remain; non-debug producer metadata
must also agree. A changed helper body and a changed real C++ callback inventory
both refuse. An explicitly selected helper still comes from its authoritative
unit. Unmarked source bodies remain imports. No native import is silently
converted or authorized, and cached inputs are unchanged.

The actual entry/publication/link host pipeline opens one two-export object
with **3 source functions / 2 entry programs / global 3, static 0 / 4 planned
copies / duplication 1.33 / scope joins 0**. A helper shared by both entries
is one body in the ELF and one stock-visible subprogram copy in each program.
Thirty-six host comparisons cover source results and shared constant storage;
ABI/pointee, typed dispatch/native-counting, import, dependency and SCC controls
also pass. Conservative metadata comparison can still refuse independently
emitted records that cannot be matched; an authoritative unit remains available.

An ordinary two-entry diagnostic from those same cut units executes in real
**four-vCPU / 3-GiB KVM**, existing Linux **7.1.8-00303-g48cdc9785170 #108**,
LLVM **18.1.3**, stock guest libbpf **v1.8**, flags **0**, original syscall type:
**2 programs loaded / 3 unique fixture functions / 4 actual copies / global 3,
static 0 / 48 result comparisons on CPUs 0–3 / verification 128 us**. Load wall
time is **779,340 ns**, one diagnostic sample, not a call-cost measurement.
No L1/native publication or BusyBox substitution occurs. An earlier #17 guest
admits both programs in 101 us; its invocation attempt then refuses because
that NET-disabled image lacks test-run support. Both consoles are preserved;
six programs were loaded across the three attempts, representing the same
three source functions, not six distinct admissions.

**Per-call costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0**.
R's separate completed c775 round reports **747 built / 19 admitted and bound /
17 exercised / 16 clean running of 1,009**. Its largest failure cluster is
322 native kfunc permission failures; this step does not change those verdicts
or establish general L1 imports. Dynamic shared-entry cost/placement and full
linked BusyBox publication/execution remain open.

Raw `results/lk-shared-retained-20261005.tar.gz` includes the previous refusal,
actual stale-body/candidate controls, three guest consoles, exact small objects
and commands. Initial host harness omissions (native BTF-list argument and
shared-library constant binding) were corrected before the final controls.
Completed own host/guest builds removed and results compressed; retained images
reused read-only. No kernel/verifier change or retired generator used.

## Cut graph includes retained helpers' real imports (2026-10-05)

The C++ fallback graph previously scanned only each cut root. In an actual
two-level retained-helper cut it produced two groups, listed `local_two` as
a native candidate despite its absent native FUNC BTF, and omitted the real
`bar` call inside `local_one`. The new iterative traversal follows reachable
compiler-marked local definitions and typed candidate inventories. It groups
the two roots selected by the fixture census together, preserving both private bodies,
without inventing a native helper import. When M3 already assigns `bar`, its
component stays unchanged, the actual `bar` import resolves by BTF, and its
component precedes the new root group. The linked edge remains pending L1
lowering rather than becoming a native call.

Admitted roots and M3-assigned functions remain graph boundaries even when U
retains a verified provider copy. Selected providers still use authoritative
units in assembly. The `retained_local_functions` report is private-body cache
evidence, separate from census membership/exports; it grants no ownership or
field authority. Only reachable marked bodies are followed. Cyclic traversal
terminates with a visited set; recursive BPF admission remains the stock
verifier's decision. Source/cache bodies are unchanged, and 12 host comparisons
plus direct/indirect/provider, manifest, collection and import controls pass.
The fixture's two census pass rows exercise planner selection; they are test
inputs, not separate per-function verifier measurements.

The actual entry/publication/link host pipeline opens **one object / two export
programs / four source functions**, with no pending import. One shared `bar`
body is reached by two entries: planned copies **5 / 4**, duplication **1.25**.
This typed object **refuses load before verification** on the retained guest:
that kernel has no native `bar` FUNC attach target. It is a real matching-image
limit, not an admitted or executed component. No ELF/type/attach repair was made.

An ordinary one-entry diagnostic built from the same compiler-derived group
stock-admits in **four-vCPU / 3-GiB KVM**, retained Linux **7.1.8+ #17**, LLVM
**18.1.3**, guest libbpf **v1.8**, flags **0**: **1 program loaded / 4 unique
fixture source functions / global 4, static 0 / 4 copies, duplication 1.0 /
scope joins 0 / verification 102 us**. Its three linked member calls are
ordinary subprogram edges; the object contains no native target import.
The earlier guest admits the same fixture with 114 us, before final controls;
cumulative successful loads **2**. Neither guest invokes it, publishes the
typed exports or substitutes BusyBox functions.

**Per-call costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0**.
R's separate completed frozen-260 result remains **143 built / 22 admitted and
bound / 18 clean running of 991**. Its current c775 build is still ongoing,
so no new composed count or paired cohort gain is attributed to this step.
General L1 import emission and full linked BusyBox publication remain open.

Raw `results/lk-retained-graph-20261005.tar.gz` includes old/new plans, both
guest consoles, the typed loader refusal, exact small objects and compiler
controls. Initial inventory-mode harness argument failure is retained. Own
completed host/admission builds are removed and results archived; one active
LK build and retained image reused. No removed producer restored/called,
source/IR regex, kernel change or verifier change.

## Retained callback members reach typed dispatch (2026-10-05)

The real C++ candidate-discovery/native-cut pipeline produces a two-target
callback whose required bodies are local members. The previous linker refused
that inventory with `component member needs typed indirect lowering`, before
I's existing typed dispatch could call the retained definitions. LK now checks
each member ABI and address record, preserves the runtime pointer and complete
candidate set, and retains metadata-only bodies until dispatch emits direct
calls. Static members from explicit authoritative units receive the same
temporary cut retention; dispatch releases it. Single-target direct-native
restoration still requires exact constant address identity. Cross-component
indirect imports still refuse pending L1 lowering; no target is silently
reclassified as native or specialized to one callback.

Graph rows distinguish `compiled_indirect_candidate`; layout reachability is
`candidate_upper_bound` until dispatch, with planned copy counts carried as
such in the build report. Direct-only layouts retain `direct`. Candidate
placement is not emitted-body or execution evidence and does not infer component
ownership. Source/cache bodies and signatures remain unchanged. Global/static
and explicit-member host controls pass **72 comparisons**, including misses
and a mixed native callback whose transition counter increments exactly six
times. Missing-address and stale-ABI controls refuse. Actual U/R entry assembly,
manifest/collection/import contracts and scope-policy controls pass.

Real **four-vCPU / 3-GiB KVM**, existing Linux
**7.1.8-00303-g48cdc9785170 #108**, host LLVM **18.1.3**, guest libbpf **v1.8**:
**3 programs loaded together / 3 unique fixture source members**, **216 result
and dispatch-miss comparisons**, **one actual copy/member/program, duplication
1.0 per variant object**, **scope joins 0**. The three alternate fixtures
contain nine FUNC copies together; this is not a multi-entry sharing benchmark.
Loaded BTF confirms **global 3 / static 0** in the
preferred independently verified form; two caller-context controls each have
**global 1 / static 2**. Verification times **194 / 294 / 232 us**, total
**720 us**. All programs use stock raw-tracepoint admission, flags **0**; the
diagnostic loader explicitly selects that type for a context-free compiler
entry. Native entry publication, replacement and BusyBox substitution are not
tested. There are no native target branches in these three objects; the mixed
native counting control is host-only.

The first guest on retained Linux **7.1.8+ #17** stock-admitted one global
program (**176 us**) but test-run returned **ENOTSUPP**: that small kernel lacks
networking/test-run support. Its raw failure is retained. The completed guest
uses the existing shared image, SHA-256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
no kernel/configuration/verifier change or rebuild. **Total successful loads
including that failed invocation attempt: 4**, with the same three unique
fixture members. Initial fixture setup failures are also retained.

**Per-call costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0**.
R's latest separate frozen-260 round is **143 built / 22 admitted and bound /
18 clean running of 991**. Its largest cluster is unavailable `write_ibpb`
imports (**808 roots**), requiring U's assembly import/authority path. The
recorded cut inventory has eight available indirect roots, but their unit paths
no longer exist, so this step performs no paired R cut/admission comparison.
Do not promote host comparisons or fixture execution to a cohort gain.
General L1 import emission and full linked BusyBox publication remain open.

Raw: `results/lk-indirect-members-20261005.tar.gz`, including both guest
consoles/identities, exact small objects, compiler output and controls. Completed
own host/guest builds are removed; the existing active image is reused. No
deleted Python producer restored/called and no source/IR regex introduced.

## Required local bodies and export-only entries (2026-10-05)

U's C++ cut marks required image-addressed bodies without native FUNC BTF as
`ebpfos.cut.retain`. LK previously deleted such a helper when its symbol was
outside explicit component membership. The actual cut fixture becomes an
`import_boundary`; its old linked object refuses libbpf opening with
`unrecognized extern section '.text'`. Native fallback cannot replace a body
the compiler retained precisely because it lacks a callable native contract.

`link.cpp` now preserves marked local bodies in module and cached-unit paths.
They remain ordinary verifier-visible subprograms, with unchanged instructions
and source signatures. Explicit members still use their authoritative units.
Two competing retained copies refuse via LLVM's ordinary multiply-definition
diagnostic; giving the helper its own unit produces one shared ELF body used
by two entries (two per-program helper copies). Unmarked outside bodies and
unsupported genuine indirect-member inventories keep their existing behavior.
No arbitrary closure or component ownership is inferred.

The compiler inventory now distinguishes `unit_root` from `component_entry`.
Python orchestration prepares the former and emits native entries only for the
latter, selected from C++ manifest exports. In the real entry/publication/link
pipeline, both an implicit retained helper and an explicit private helper build
as **2 source members / 1 program / 1 export**. Actual native ELF BTF has no
helper FUNC (fixture DWARF disabled without changing its body); a direct helper
entry request still reports `native_btf_function_count_0`. The component build
does not request that entry. Cached inputs are unchanged; 12 host comparisons,
authoritative sharing, ABI/state refusals and manifest controls pass.

Real **four-vCPU / 3-GiB KVM**, Linux **7.1.8+ #17**, LLVM **18.1.3**, guest
libbpf **v1.8**: one explicit-member control and one automatically linked object
both stock-admit. **2 successful program loads / 2 unique fixture source
functions**, **2 global / 0 static**, one helper copy per entry, duplication
**1.0**, scope joins **0**. Verification is **63 + 49 = 112 us** (linked object
49 us); load wall times are recorded separately, without a performance claim.
The final compiler emits byte-identical objects to these successful guest inputs.
No fixture invocation or native publication is claimed for this admission run;
the full entry pipeline objects were checked on the host only.

Raw compiler, old opening failure, pipeline and stock logs are compressed at
`results/lk-retained-members-20261005.tar.gz`. The initial diagnostic wrongly
passed a raw cut unit with no admission section; its guest reports zero programs
and failure. The corrected control uses the existing C++ entry selection, and
that raw failure remains in the archive. A fixture license/section name collision
in the host image control was also corrected. Completed own builds/staging were
removed; the one active runtime image/BTF is retained. No deleted generator was
restored/called and no kernel, verifier or ELF rewrite was introduced.

**Programs loaded 2 / admitted fixture functions 2 (BusyBox gain 0) / per-call
costs unmeasured / linked BusyBox composed 0**. General L1 import emission and
unified linked publication remain open. R's completed a306 count stays **14
clean running of 1,020**; the canonical 983 cohort has no linked running result.

## Local members versus represented imports (2026-10-05)

The C++ planner previously treated a defined member's FUNC record as a
cross-component import whenever its source symbol appeared in a manifest
binding. A real non-inlined `foo` body in the caller object consequently
required a second exporter object. It also rejected unused, refused manifest
contracts before inspecting the selected objects. Conversely, standalone
object checking returned success for a represented import whose manifest
binding was refused, since only collections had that early refusal.

`link.cpp` now identifies represented source imports by **extern FUNC BTF
linkage**. Defined global/static members stay local. Their caller-only
collection now has zero cross-component imports and needs no exporter;
both global and static body controls pass. An absent invalid contract remains
in the full manifest's refusal diagnostics but does not block the compiled
subset. A represented refused import now fails both standalone and collection
checking. Actual stale width/pointee contracts, missing actual dependencies,
export checks and real cyclic stub-first schedules retain their refusals/order.
Native candidates still require counted U binding. Future L1 thunks require
their own binding records; extern-source planning does not install them.

Actual Clang/BTF collection, standalone export/import and full manifest
controls pass with LLVM **18.1.3**, host libbpf **v1.3**. Old false refusal,
false dependency and standalone false acceptance are reproduced with the
previous **294a7898** C++ executable. Raw plans, small objects and logs are
archived at `results/lk-extern-imports-20261005.tar.gz`. Completed own host
outputs were removed; one active runtime image/BTF remains. No deleted
generator was restored/called, and no kernel, verifier or object rewrite was
introduced.

**New programs loaded 0 / new admitted functions 0 / per-call costs unmeasured /
linked BusyBox composed 0**. This is a host compiler-plan correction; no new
KVM execution is claimed. R's completed a306 count stays **14 clean running
of 1,020**, separately. The latest canonical **1,013-root / 983303c45** cohort
has no matching-source composed measurement. General L1 import emission and
unified linked publication remain open.

## Alternative scope sites in linked members (2026-10-05)

The C++ resolver's scope analysis lost caller-held effects when a helper opened
one scope on either branch at different instruction sites. The old linker
reported zero joins and left the opener global. Its freshly emitted preemption
and RCU programs both fail stock verification: their separately checked callers
reach an unmatched enable/unlock because a global callee supplies no caller-held
scope. This is an observed member-placement failure, not a verifier budget issue.

The LLVM analysis now merges equal-depth effects while retaining alternative
sites. Caller-held openers become static; balanced callers remain global.
Unequal depths, CFG loops and recursion remain unresolved. Alternative pair
combinations are placement candidates and can overapproximate correlated paths;
they are not executed-pair counts or a proof. The branch fixture reports **4
site pairs** (two preemption, two RCU), joining **2 function pairs**. Source
bodies and stock verifier semantics are unchanged.

Real **four-vCPU / 3-GiB KVM**, Linux **7.1.8+ #17**, LLVM **18.1.3**, guest
libbpf **v1.8**, ordinary stock syscall-program loads: the old linked entries
and ordinary Clang global controls reject; the new component object admits
**2 programs / 4 fixture source members**, with **2 global / 2 static** members,
**4 copies / duplication 1.0**. Loaded kernel FUNC records confirm that policy.
Stock verification is **192 + 163 = 355 us**; accepted object-load wall time is
**3.882 ms**, reported separately. The unmatched entry still rejects at its exit
inside a disabled region. Straight-line/typed-boundary, alternative closer,
unequal-depth, cycle, recursion and manifest-resolution host controls pass.
The runner now consumes the tested compiler pair count instead of hard-coding it
and labels load wall time accurately.

Raw old/new objects, placement reports and stock logs are compressed at
`results/lk-scope-branches-20261005.tar.gz`. Completed guest staging and host
build outputs were removed; the single active runtime image/BTF remains.
No deleted generator was restored/called and no kernel change was needed.

**Programs loaded 2 / admitted fixture functions 4 (BusyBox gain 0) / per-call
costs unmeasured / linked BusyBox composed 0**. This admission diagnostic does
not execute the fixture. R's completed a306 result remains **14 clean running
of 1,020**, separately; current matching-cohort linked execution, general L1
import emission and unified linked publication remain open.

## Cached member pointee contracts (2026-10-05)

The C++ assembler previously compared LLVM function ABIs before joining cached
members. With opaque pointers, that allowed a caller's `struct payload *`
layout to disagree with its authoritative callee unit. An unchanged caller
stores `{100, 7}` in one field order; the stale callee reads the other order.
The old linker accepts the combination and the linked host result is **100**,
where the unchanged source returns **7**. Same-size recursive records and
array shapes reproduce the same wrong result. This is a compiler mislink,
not a verifier-limit problem.

`link.cpp` now compares retained source type layouts before LLVM coalesces
declarations/definitions. Its C++ structural comparison follows pointees,
record fields and array dimensions, terminates on recursive types, and ignores
typedef aliases and file/line identities. All three stale-unit cases refuse;
matching layouts/aliases pass **24 linked host comparisons**, input order is
stable and cached inputs are unchanged. Missing source records and forward
declarations remain incomplete evidence, not a complete contract proof.
Actual BTF contracts and stock verification remain separate requirements.

Actual U/R unit assembly, aggregate/byval layouts (20 host cases), two pointer
entries with separate storage, and wide/byval/context entries (8 host cases)
pass. LLVM **18.1.3**, host libbpf **v1.3**; no kernel, verifier, native-source
body or ELF change. Python only runs controls and records their results; no
deleted generator was restored or called. Raw old wrong results, refusals,
matching controls and compiler logs are compressed at
`results/lk-unit-pointees-20261005.tar.gz`. Completed host outputs were removed;
the runtime image/BTF and active entry inputs remain in the reused LK build.

**New programs loaded 0 / new admitted functions 0 / verification time and
per-call costs unmeasured / linked BusyBox composed 0**. No new KVM run was
needed for the compiler-layout fix. R's newest completed a306 round is
**758 emitted / 17 admitted / 14 clean running of 1,020**, a separate
per-function result; the current **991-root / 26081f95a** cohort remains
unmeasured end-to-end. General L1 import emission and unified linked publication
remain open.

## Compiled collection dependency order (2026-10-05)

The C++ collection planner previously required every dependency in the full
component manifest, even when its source import was absent from the compiled
object. A two-object control with an unused third-component import reproduces
the false missing-dependency refusal. A manifest-only reverse edge also
incorrectly creates a cyclic group despite no such call in the exporter ELF.

`link.cpp` now checks the actual objects first and builds the collection graph
from their checked `component_import_symbols`. The same two-object subset
passes; the absent reverse edge yields an ordinary dependency-first order.
Adding an actual reverse import to the exporter restores the two-component
`stubs_first` SCC. Required dependencies and stale scalar/pointee contracts
still refuse. The full manifest graph remains a separate diagnostic. These
are BTF-backed source-import plans, not runtime binding or installed stubs;
future L1 thunk emission must supply its own binding records.

Manifest/member/native-counting controls, actual export/import BTF controls,
and compiled collection controls pass with LLVM **18.1.3** and host libbpf
**v1.3** (reported by `libbpf_version_string`).
Raw old refusal, new subset/cycle plans and logs (including a corrected C++
JSON-copy build error) are archived at
`results/lk-represented-imports-20261005.tar.gz`. The completed host-test
directory was removed before rebuilding; the sole active runtime image/BTF
and entry inputs remain. No deleted generator was restored or called.

**New programs loaded 0 / new admitted functions 0 / verification time and
per-call costs unmeasured / linked BusyBox composed 0**. No new KVM run was
needed for this scheduling fix. R's recorded **11/993** clean running count
on 5ed remains separate; the current **1,004-function / 12cafedb2** matching
cohort is still unmeasured end-to-end. General L1 component-import emission
and unified linked publication remain open.

## Actual caller import contracts and disk cleanup (2026-10-05)

C++ binding previously compared importer/exporter manifest records and the
actual compiled export, but did not inspect a compiled caller's import BTF.
The two-component control reproduces an accepted plan for `foo(int)` in the
caller ELF while the manifest and exporter require `foo(long)`. Its exported
entry ABI remains unchanged, so the old export-only check misses truncation.
`link.cpp` now compares represented cross-component source imports against
their resolved prototype and interface layout versions using binary BTF.

The stale scalar width is refused; a second control keeps the caller's
scalar entry ABI unchanged while changing its imported `struct object` from
16 to 24 bytes, and is also refused. Matching contracts pass, with actual
component-import counts **1 caller / 0 exporter**. Reversed collection order,
dependency closure, SCC stub-first scheduling, stale manifest refusals,
counted-native separation and the existing binary export/type controls pass.
ELF objects are read only. Imports absent from the compiled subset are not
counted; future lowered L1 thunks still require emitted binding records.
This is a host planner result, not loaded-program or runtime-binding evidence.

Before building, LK removed **23 inactive build directories**, reducing its
footprint from **824 MiB to 96 MiB** (99 MiB after the C++ rebuild). Only
active entry inputs/compiler tools and one runtime image/BTF variant remain;
the completed 646-MiB kernel build tree was removed. Reusable runtime files
are `.build/lk-component-linker/runtime-typed-export/{bzImage,vmlinux}`.
All completed LK result directories are compressed. Raw reproduction and
refusals, including small actual caller objects, are in
`results/lk-actual-imports-20261005.tar.gz`; no large IR/image was added.

**New programs loaded 0 / new admitted functions 0 / per-call costs unmeasured /
linked BusyBox composed 0**. No new KVM run was needed for this contract-reader
fix; R's completed running count remains separate. General L1 component-import
emission and unified linked publication remain open. No deleted producer was
restored/called and no source/IR text parser or kernel change was introduced.

## Typed export publication after unit assembly (2026-10-05)

The previous run's namespaced helper stock-verified but L1 published its
context root instead of its typed implementation. C++ assembly now marks
global typed helpers with the BTF declaration tag
`ebpfos.component.typed_entry`; pointer/context helpers are excluded. The
binary object checker refuses a namespaced typed export whose marker was
lost. L1 kernel **26081f95a** resolves the marker from loaded function-info
and retains all global-verification, native-prototype, JIT and lease checks.
The original `ebpfos_function_entry` ABI remains supported. Code production
stays in LLVM C++; publication is the policy-free L1 operation.

Four-vCPU / 3-GiB KVM, Linux **7.1.8+ #17** diagnostic, LLVM **18.1.3**,
libbpf **1.8**, flags **1024**: the actual namespaced P entry passes 10,000
native comparisons, then another 10,000 after the refusal controls; the old
original-name object passes 10,000 too. Each retains original caller PC,
complete step execution, zero fallbacks and one invocation lease per logical
call, with no active invocations at the end. Inputs use fewer than 4,096
iterations; this is bounded fixture evidence, not a source-equivalence proof.
Source policy is **0 global / 0 static / 1 folded**, duplication **1.0**,
scope joins **0**. Kernel BTF reports the global root and typed helper.

Five additional control programs stock-verify, then publication refuses
ambiguous markers, unequal return widths, parameter markers, static helpers
and marked roots with **EPROTOTYPE**. Successful loads total **8**: three
source-provider loads and five refusal controls; **1 unique fixture source
admitted**, no BusyBox admission gain. Source-provider verification is
**5,849 / 5,330 / 4,345 us**; controls **843 / 283 / 289 / 879 / 273 us**,
total **18,091 us**, successful object-load wall total **138.951 ms**.

C++ manifest/import/member/SCC controls, compiled-collection dependency
order/refusals, actual ELF/image contracts, mixed checked-context entries,
two pointer maps and 224 resumable host comparisons pass. Raw
`results/lk-typed-export-20261005.tar.gz` includes both successful and failed
control attempts, the actual objects and diagnostic image. Initial fixture
license spelling, fentry return and map-ownership failures and the corrected
BTF enumeration bounds are retained. Image SHA-256:
`2c04986c810baeeece35fac94276789097998b39653c9e655b4dc1e590ee844d`.

**Per-call costs unmeasured / fixture composed 1 / linked BusyBox composed 0**.
M2 now records a 997-root / 4bce canonical cohort, still unmeasured end-to-end;
R's completed 5ed **11/993** clean running result remains separate. General
L1 component-import emission and full linked-cohort publication remain open.
No deleted Python generator was restored/called, native body rewritten,
source/IR text parsed, ELF repaired, or verifier rule/limit changed.

## Folded source-member placement (2026-10-05)

P's C++ source-caller and resumable producers retain some source bodies only
inside `ebpfos.component.entry-only` entries. LK already folds their private
implementations with LLVM's ordinary inliner. Its layout census now follows
entry-only metadata on every reachable function, including typed helpers,
and reports the source as `inlined_entry`. Previously those bodies disappeared
from source-copy counts. The two-source resumable control now reports one
global source and one folded source, duplication **1.0** instead of **0.5**.
Its 224 host comparisons, ordinary-caller/nonexport refusals, whole-module and
previously inlined controls pass; the mixed checked-context control still
passes eight host comparisons. Assembly bitcode for the actual P caller unit
is byte-identical before/after this reporting fix.

Actual P producer output was linked and loaded on its retained Linux
**7.1.8+ #15**, four-vCPU / 3-GiB diagnostic image, LLVM **18.1.3**, libbpf
**1.8**, flags **1024**. Both the assembled-unit and whole-module objects
stock-verify: **2 cumulative loads / 1 unique fixture source admitted**.
Verification times **2,129 / 3,890 us** (total **6,019 us**); object-load wall
times **9.035 / 45.750 ms**. Each reports two global kernel BTF FUNC records
(root and typed helper); source policy is **0 global / 0 static / 1 folded**,
source duplication **1.0**, scope joins **0**. This does not invent an
independently verified source FUNC.

The assembled-unit object passes C++ binary export/image contracts but fails
the native differential oracle after publication. The retained L1 image finds
typed exports only by the literal name `ebpfos_function_entry`; LK namespaces
helpers as `ebpfos_entry_<hash>` for multi-entry objects. Consequently it
publishes the context root, whose result is zero, instead of the typed helper.
No kernel/oracle/name workaround was applied to that object. The supported
whole-module path retains the producer's original name and passes **10,000
native comparisons across all four CPUs**, original caller PC, complete
resumable loops, zero fallbacks and one lease per logical call, with zero
active invocations. This is a single-entry diagnostic, not multi-entry
publication evidence or a BusyBox gain.

Raw `results/lk-entry-only-20261005.tar.gz` retains both objects, placement tables,
the failed guest (including its poweroff timeout), and the successful guest.
Image SHA-256:
`5f2b208461b55636abc4a96eaf4aa85dc183de89fdb7de25b971383cef24acdd`.
No removed producer was restored/called, native source rewritten, source/IR
text parsed, or verifier semantics/limits changed. **Per-call costs unmeasured /
fixture composed 1 (whole-module only) / linked BusyBox composed 0**. R/I's
recorded c58 composed **10/1,016** stays separate; current canonical
**1,020 / 6566** end-to-end running remains unmeasured. S/R need generic typed
export selection that uses the checked export identity, and refuses missing
or ambiguous exports rather than silently choosing a context root. General
L1 component-import emission and full linked publication remain open.

## Consume unified compiler emission facts (2026-10-05)

R's completed c58 table distinguishes compiler-side link failure from emitted
ELF relocation failure using `compiler_emitted`. The C++ planner previously
inferred emission from `link`, inflating the recorded **743** emitted objects
to **787** by counting 44 pre-codegen failures. It now uses the explicit
column when available: only `1` counts; pending/empty is unmeasured. Legacy
tables retain their existing inference. Import contracts, member selection,
admission facts and dependency/SCC order are unchanged.

Recorded-table controls now report **743 emitted / 10 admitted** for R c58,
**766 / 10** for I's later c58 round, and **146 / 13 raw admissions** for M2's
current **1,020 / 6566** compatibility projection, excluding its 12 pending
builds from emissions. That projection is not matching-source compilation;
its stale INVLPG descriptor admission remains semantically invalid as recorded
in M2's `KOPERATION-ID-DRIFT.md`, and is not a composed gain. The census-only
controls use an empty manifest to isolate parsing/counts, not to invent a
component or establish ownership. C++ manifest/refusal/SCC and actual cut-unit
regressions pass, including explicit pre-codegen versus emitted link failures.

Raw `results/lk-cpp-unified-tsv-20261005/` retains the old inflated plan and
new counts, plus the initial empty-emission-field refusal corrected before
delivery. No kernel/codegen change or new KVM run was required for this report
consumer fix. No removed producer was restored/called; no source/IR parser.
**New programs loaded 0 / new admitted functions 0 / per-call costs unmeasured /
linked BusyBox composed 0**. R/I's recorded **10/1,016** composed result is
unchanged; current 1,020-root running remains unmeasured. Full linked-cohort
publication and general L1 component-import emission remain open.

## Private storage for multiple pointer entries (2026-10-05)

The C++ planner remains the owner of members, symbol/type/version resolution
and dependency/SCC load order. Assembly's next observed collision was two
pointer entries' independently generated `ebpfos_result` maps. The publisher
now marks its map and BTF type-ID declaration with the source entry's private
storage identity. C++ unit assembly namespaces only that marked storage,
updates BTF variable names, and retains each pointee and relocation kind.
Native writable globals still need one binding; the existing conflicting
layout/value/GEP/symbol/writable-state controls continue to refuse.

The actual two-pointer C++ publisher control moves from **duplicate state
refusal** to **one opened object / two entry programs / two distinct maps**,
one `.maps` section. Binary BTF retains separate `node` (16-byte) and `other`
(24-byte) pointees. Source policy is **0 global / 2 static**, duplication
**1.0**, scope joins **0**. Reversing input rows gives identical bitcode;
single pointer/scalar contracts and manifest resolution controls pass. This
host control claims no stock admission or execution for either fixture member.

The real linked `s_slot_pointer_return_body` is also compiled from unchanged
matching Kbuild bitcode, with its renamed map, and runs I/S's unchanged native
pointer oracle in **four-vCPU / 3-GiB KVM**, stock Linux **7.1.8 #59**, LLVM
**18.1.3**, libbpf **1.8**, flags **1024**. **4 cumulative program loads / 1
unique fixture source admitted**, **4,000 native comparisons**, pointer/NULL
identity, exporter rebind, separate **EIO** first fault, rollback and zero
active invocations pass. Kernel BTF confirms **0 global / 1 static source**
plus its private typed helper in each entry copy; source duplication **1.0**,
scope joins **0**. Verification **834/262/248/246 us**, total **1,590 us**;
object-load wall total **59.715 ms**. The image is the retained diagnostic
`4f4fa1185cb9e29c67a90b277817a7be9bae076d0011af5d8648003c6a487c52`,
not the current canonical image.

Raw `results/lk-private-storage-20261005/` includes the initial metadata
replacement assertion, missing diagnostic bpftool, and refused synthetic fault
record/typedef contracts. The final synthetic fault fixture retains the
image's exact BTF typedefs and complete debug types; no contract check was
weakened. The native body and verifier are unchanged. No removed producer was
restored/called and no Python code or ELF generation was used.

**Programs loaded 4 / admitted fixture sources 1 / per-call costs unmeasured /
fixture composed 1 / linked BusyBox composed 0 / cohort gain 0**. The current
993-root canonical end-to-end running count is unmeasured. R's completed c58
round is **10/1,016**, a separate per-function native-binding run; this step
does not claim a linked-cohort gain. General L1 component-import emission and
full linked-cohort publication remain open.

## C++ checked-context entries (2026-10-05)

I's `6e39f1eb` adds `typed-native-context` for wide/by-value native signatures.
LK's previous C++ output omitted these entries from the pair table and made
the wide source member global again. C++ now emits their empty-helper pair,
retains the producer's static source policy, and checks actual root BTF/ABI and
the exact ELF fentry target against image-checked manifest contracts. No packed
helper is exposed as a native export. The checked root's BTF is a context ABI;
this mode does not claim that it retains a nonexistent typed native helper.

A mixed three-member/three-entry control also exposed LLVM renaming a static
member linked after another unit's declaration. C++ now carries caller-context
policy separately while merging symbols, then restores static linkage.
Host controls retain **1 global scalar / 1 static wide / 1 by-value body
inlined into its entry**, with all three pairs and **8 native host comparisons**.
Image/prototype, wrong-target, empty-helper and ordinary typed/pointer contract
controls pass. `inlined_entry` layout rows explicitly count folded source
bodies; they do not claim independently verified subprograms.

The actual linked output passes I/S's existing eight-word/by-value native
oracle in four-vCPU / 3-GiB KVM, stock Linux **7.1.8 #59**, LLVM **18.1.3**,
libbpf **1.8**, component flag **1024**. **4 cumulative program loads** (three
correct-provider copies and a synthetic first-fault provider), **1 unique
fixture source admitted/exercised**, **3,000 native comparisons**, exporter
rebind, separate **EIO** first fault and rollback pass, **0 active invocations**.
Kernel function-info shows only the one global checked root in each copy:
**0 global / 0 static source subprograms / 1 inlined source body**. Its single
entry contains one source body, duplication **1.0**, scope joins **0**.
Verification **560/193/193/186 us**, total **1,132 us**; total load wall
**14.622 ms**. Image SHA-256
`4f4fa1185cb9e29c67a90b277817a7be9bae076d0011af5d8648003c6a487c52`.
This is the retained diagnostic #59 image, not canonical d93.

The actual linked build driver passes native-context export checks, reports
one inlined member/copy and duplication 1.0, and emits an object **byte-identical
to the measured KVM provider**. Its summary distinguishes checked typed helpers
from checked context exports.

Raw `results/lk-native-context-20261005/` retains host controls and KVM output,
including the initial local-symbol failure, diagnostic wrapper build/query
failures and an initial build-driver configuration failure. The original I/S
oracle is reused unchanged; the wrapper adds load timing and kernel BTF output.
No native source rewrite, source/IR regex, object repair, verifier change or
removed producer is used. **Programs loaded 4 / admitted fixture sources 1 /
per-call costs unmeasured / fixture composed 1 / linked BusyBox composed 0**.
No cohort gain is claimed; current 1,028-function end-to-end running remains
unmeasured. General L1 component-import emission remains open.

## Linked map data exports (2026-10-05)

I's `b8d01b32` fixes the entry publisher's missing-BTF/map retention failures.
LK still rebuilt map retention with `llvm.used`: a two-map component reproduced
two ELF `.maps` sections and libbpf **-4005**, `bad map relo against first_map`.
The linker now retains maps with `llvm.compiler.used` and emits
`--public-api-out` for defined global functions, map definitions and license
data. The orchestration driver consumes those C++ decisions through ordinary
LLVM internalization. The same control then has one `.maps` section, two
distinct maps and two programs, and opens successfully. No ELF repair or
mutable-state duplication is used. Later lowering-created maps still need
their producer's finalization; multiple pointer entries' same-named result
maps still need compiler-owned identities and are not silently renamed here.

Four-vCPU / 3-GiB KVM on canonical **d93**, stock Linux **7.1.8 #7**, LLVM
**18.1.3**, libbpf **1.8**, flags **0**: **2 active programs / 2 admitted fixture
functions**, **2 global / 0 static**, duplication **2/2 = 1.0**, split scope
joins **0**. Verification **115 + 80 = 195 us**, object-load wall **3.207 ms**.
Image SHA-256 `05bf894843c1a534de0db38b7e73d3711915f64acc16cd408a678a0a74ce860a`.
The fixture is outside the cohort. Host pointer-context contracts (including a
function-local typedef), manifest resolution and compiled-collection order
controls pass. The actual build driver also rebuilds the retained matching-6506
`arch_cpu_idle_exit` unit through its new C++ public table, export contract and
libbpf opening; that host check is not a fresh d93 admission. Raw output:
`results/lk-map-exports-20261005/`.

**Programs loaded 2 / admitted fixture functions 2 / intra- and cross-component
call costs unmeasured / linked BusyBox composed 0**. No source invocation or
publication occurred, and no BusyBox admission/running gain is claimed. The
current **1,028-function** end-to-end running count remains unmeasured.

## Matching-image C++ planner and admission subset (2026-10-05)

The refreshed **990-function / 6506** M3 manifest gives **324 unique / 242
ambiguous / 424 unassigned** members and 107 selected candidates. C++ resolves
**5,223** symbol/type/version contracts, refuses **5,694** (4,108 ambiguous
export owners), and leaves **19,180** native candidates requiring counted U
binding. Its dependency schedule has **12 cyclic SCCs**. These are discovery
plans, not admitted owners, installed stubs or measured transitions.

Of M2's seven prior per-function admissions, six are unassigned and C++ derives
six singleton call-graph diagnostics. `special_mapping_close` belongs to the
large `struct:vm_area_struct` candidate; this run does not build that component
or claim a partial owner. Unlike the prior compatibility reloads, the six
diagnostics are cut and rebuilt from **matching 6506 IR/BTF**. Five pass actual
export/image layout checks; `vruntime_eligible` still refuses the emitted
`cfs_rq` layout and its rejected object is removed. The frozen P/U/I/V compiler
snapshot is `6928c24a` with LLVM **18.1.3**, plus the current LK linker/finalizer.

C++ now obtains native-function availability directly from its libbpf image
BTF model; `build-component.py` no longer supplies a separate name inventory
to the linker. The legacy explicit list remains supported. Real Clang
named-call controls produce **identical bitcode** with the two inputs; I still
lowers only the native outside call through its counted path. Pending component
calls remain pending, and stock libbpf refuses the unresolved export. Binary
image-contract and compiled-collection controls pass. No code or ELF is
generated/repaired by Python.

Four-vCPU / 3-GiB KVM, stock Linux **7.1.8 #6**, guest libbpf **1.8**, component
flag **1024**: **5 programs active / 5 source functions admitted**, **5 global /
0 static**, duplication **5/5 = 1.0**, split scope pairs joined **0**. Members:
`__accumulate_pelt_segments`, `arch_cpu_idle_exit`, `fault_in_kernel_space`,
`irq_fpu_usable`, `rcu_is_cpu_rrupt_from_idle`. Verification is
**303/67/131/228/166 us**, total **895 us**; total object-load wall **17.314 ms**.
Image SHA-256 `5dbc1c3624d2c09bf4b593c9ae39b7d622b3b18faf440ec5522d2537a4987b3d`.

Raw `results/lk-cpp-current-20261005/` contains the C++ plans, matching-source
cut, builds, exact input/compiler hashes and KVM output; large logs/JSON are
compressed losslessly. Reused final objects and C++ pair tables are under
`.build/lk-component-linker/current/`. M2's seven admissions use old de109
objects, so this subset establishes no paired census gain. No source invocation,
publication or BusyBox run occurred. No shared member appears here to support a
measured placement choice. **Programs loaded 5 / admitted functions 5 /
intra- and cross-component costs unmeasured / linked BusyBox composed 0**.
M2 repinned during this run to **1,028 / d93**. The results above remain the
matching **6506** subset and are not credited to that new cohort. Its end-to-end
running stays unmeasured; no removed generator used.

## Compiler-private subprogram finalization (2026-10-05)

R/M2's sole recorded linker-stage failure is `cputime_adjust`: libbpf reports
`no .text section found yet sub-program call exists` / **-4005**. The section
exists; P's actual MC division lifter emits a private helper without an ELF
FUNC symbol. C++ `ebpfos-component-subprograms` retains private helpers as
internal/static functions and supplies named lowered-ABI BTF for compiler
helpers with integer/pointer arguments. It also retains missing names in
existing producer-supplied parameter types, including I's added status pointer.
Public prototypes and member policy remain intact. Unsupported helper ABI
shapes still need their producer's type metadata. `link.cpp` uses this rule,
and `build-component.py` runs its standalone pass after lowering.

The recorded R object, its frozen de109 recipe rebuild and the finalized
object have **byte-identical executable sections**. On current **990 / 6506**
four-vCPU / 3-GiB KVM, stock Linux **7.1.8 #6**, libbpf **1.8**, flags **1024**,
relocation succeeds and actual BTF loads. Stock verification then refuses
**`R3 type=scalar expected=fp`** at the typed entry, **1,667 us** verification /
**4.510 ms** object-load wall. **0 programs / 0 admitted cohort functions**,
admission/running gain **0**. These are de109 source compatibility controls,
not a fresh matching-image 990-function build or composed round. Image SHA-256:
`5dbc1c3624d2c09bf4b593c9ae39b7d622b3b18faf440ec5522d2537a4987b3d`.

The actual MC-lifted division fixture separately admits **1 program / 1 fixture
function**, **1 global source / 0 static source members**, plus **1 static
compiler helper**, each appearing once in kernel function-info. Duplication
**1.0**, split scope pairs joined **0**. This uses canonical stock **#4 / 4a73**,
flags **0**, verifier **26,100 us**, image `6c7dc7cf...`. The identical fixture
passes **2,000 native arithmetic comparisons** on the existing full-config
stock **7.1.8-00303-g48cdc9785170 #108**, four-vCPU KVM, verifier **4,902 us**,
image `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`.
The minimal images lack ordinary syscall test-run (errno 524); that is why
execution uses a different existing image. LLVM is **18.1.3** throughout.

Raw `results/lk-private-subprograms-20261005/` retains both final controls,
execution, byte comparisons, host BTF/collection/pointer regressions and actual
driver output. Failed attempts are retained: unnamed helper/status BTF,
diagnostic log-buffer exhaustion, serial timeout, unsupported minimal-image
test-run, and an old publisher used for a pointer host control. Earlier native
authority rejection occurred after libbpf dropped invalid BTF; it is superseded
by the valid-BTF typed-entry failure above. No removed producer, source/IR regex,
ELF repair, native body change or verifier change was used. **Cohort programs
loaded 0 / admitted functions 0 / intra- and cross-component costs unmeasured /
linked BusyBox composed 0**. Fresh canonical end-to-end running remains
unmeasured; no shared-member placement choice is supported by this batch.

## Preserve pointer-context member policy (2026-10-05)

I's C++ publisher makes pointer-returning source bodies and its typed helper
private because stock global subprograms only return scalars or void. LK unit
assembly and placement previously made them global again. A real four-vCPU /
3-GiB KVM control rejects the resulting linked I/S pointer fixture with
`Global function ebpfos_entry_f3eca586d87c() return value not void or scalar`:
**0 loaded / 0 admitted**, verifier **322 us**. Preserving that compiler-selected
private pointer policy admits the identical source member: **1 active program /
1 admitted fixture function**, **0 global / 1 static source member**, duplication
**1.0**, explicit scope joins **0**. Its typed helper is also static, confirmed
from actual kernel BTF. Verifier **500 us**; object-load wall **18.015 ms**.
Both controls use stock Linux **7.1.8 #58**, LLVM **18.1.3**, guest libbpf **1.8**,
component flag **1024**, image SHA-256
`cc88e5ddcb23f1ee7c3172dd1cc09af02ee26f7d0fedbe2bafbcac3cf670c0f1`.

C++ adds `entry_mode` to its emitted pair table. `typed-pointer-context` checks
the global admission root plus the static struct-pointer helper; the same
actual prototype, manifest, image and layout-version comparisons apply.
Ordinary `typed-export` retains its global requirement, including for legacy
three-column tables. Static scalar helpers and unknown modes still refuse.
The linker also rebuilds retention for surviving `.maps` definitions so normal
internalization keeps the BTF map global. Actual C++ mixed pointer/scalar units
compile, pass contract checks and open with libbpf; scalar admission, scope
policy and collection-order regressions pass. No source/IR regex, object patch,
native implementation rewrite or verifier change is used.

The linked object executes against I/S's existing native pointer oracle in
four-vCPU KVM: **2 loaded program copies / 1 unique fixture source function**,
**3,000 comparisons**, pointer identity/NULL results preserved, exporter-handle
rebind succeeds, **0 fallbacks / 0 active invocations** at the checks. Execution
uses frozen stock Linux **7.1.8 #59**, image SHA-256
`4f4fa1185cb9e29c67a90b277817a7be9bae076d0011af5d8648003c6a487c52`, and the
committed `428600c3` oracle. The initial execution harness failed argument
validation after another workstream changed the shared runner; no provider ran in
that attempt. Raw `results/lk-pointer-link-20261005/` retains it, both admission
controls, final execution and `summary.json`. Large BTF reports are compressed
losslessly. Multiple pointer entries still need distinct compiler-owned result
map identities; duplicate mutable state continues to refuse.

This fixture is outside the BusyBox cohort. **Programs loaded 1 in the admission
collection / admitted fixture functions 1 / intra- and cross-component costs
unmeasured / linked BusyBox composed 0**. Current pin is **992 / 4a73**; no fresh
matching-image running count or cohort gain is claimed. No removed generator
was restored or called.

## C++ compiled-collection load plan (2026-10-05)

The admission runner previously accepted caller-ordered object pairs even
though C++ already resolved the component graph. `link --linked-components
components.tsv --manifest M --image-btf VMLINUX` now checks the selected actual
ELF exports and import contracts, requires selected component dependencies,
and emits the collection's dependency-first SCC schedule. Python passes that
schedule to the existing stock load runner; it computes no binding or graph
policy. Host controls with real Clang/BTF files cover reversed input order,
cycles, missing dependencies, stale contracts and missing compiled exports.
Existing linked-export, manifest and package controls pass. Native candidates
remain counted-U requirements. Stub installation, L1 import emission,
publication and replacement epochs are not established by this plan.

The retained five old **1,031-function / f696** diagnostic units, supplied in
reverse order, pass C++ checks and load in its emitted order in **four-vCPU /
3-GiB KVM**. Stock Linux **7.1.8 #1**, LLVM **18.1.3**, guest libbpf **1.8**,
flags **0**, image SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
**5 programs remain active / 5 functions admitted**, **5 global / 0 static**,
duplication **5/5 = 1.0**, explicit scope pairs joined **0**. Verifier times
are **129/208/378/172/310 us**, total **1,197 us**; object-load wall time totals
**15.435 ms**, including libbpf and JIT. These are singleton components, so
nontrivial dependency and cycle ordering is host evidence only. No shared
member occurs here to support a measured copy-versus-L1 choice.

Raw `results/lk-cpp-load-order-20261005/` holds host controls, compiler plan,
ordered input hashes, KVM output and `summary.json`. Admission/running delta
is zero; the refused sixth old member retains its recorded type-layout
mismatch. This is not a fresh **1,015-function / de109** round. **Programs
loaded 5 / admitted functions 5 / intra- and cross-component costs unmeasured /
linked BusyBox composed 0**. Fresh canonical running count remains unmeasured;
R composition and general L1 component-import emission remain open. No deleted
producer was restored or called.

## Actual linked-export contract check (2026-10-05)

The C++ planner's historical package path checked actual ELF interfaces, but
the newer linked-object driver previously stopped at manifest resolution and
libbpf opening. `link --linked-object ELF --entry-pairs TSV` now consumes its own
compiler-emitted pairs, checks global FUNC BTF for each admission root and typed
export, and compares the actual export prototype/layout versions with the
manifest and supplied image. Python only launches that check. The driver also
supplies image BTF during import resolution. Missing, static, duplicate and
out-of-component export pairs, changed scalar width/signedness, stale manifest
prototypes and changed pointee layouts are refused. Real Clang/BPF/BTF controls
pass; checking leaves the object byte-identical. Existing package, census and
binding/SCC controls pass. This is a contract check, not verifier admission or
a proof that an export is reachable from its load program.

All five previously admitted linked diagnostic units pass this check. The
sixth, `vruntime_eligible`, has an agreeing nominal prototype but its compiled
`cfs_rq` version is `e072badd...`, versus manifest/image `13da8d83...`. Rebuilding
it through the actual driver now stops at **export_contract**, retaining the
raw mismatch and diagnostic bitcode and removing the failed object. Its prior
stock `load_weight` argument rejection remains recorded; no layout or verifier
rule is altered to admit it. V/R/M3 can inspect the emitted type graph from
`results/lk-linked-btf-20261005/vruntime-layout-mismatch.json`.

The positive driver build of `arch_cpu_idle_exit` compiles, checks one typed
export and opens. Together with the four checked retained objects, the latest
four-vCPU / 3-GiB KVM run keeps **5 programs active / 5 source functions
admitted**, **5 global / 0 static**, loaded duplication **5/5 = 1.0**, explicit
scope joins **0**. Accepted verifier time totals **1,428 us**; object-load wall
time **19.761 ms** includes libbpf/JIT, not just verification. LLVM **18.1.3**,
guest libbpf **1.8**, stock Linux **7.1.8 #1**, old matching f696 image SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`, flags **0**.
Raw `results/lk-linked-btf-20261005/` (`host/`, `cohort-checks.json`, both actual
driver builds and `kvm/`). These are the old-cohort diagnostic groups; no fresh
1,015-function de109 census or shared-member placement choice is claimed.
**Programs loaded 5 / admitted functions 5 / per-call costs unmeasured / linked
BusyBox composed 0.** Admission and running deltas are zero; the new canonical
end-to-end running count remains unmeasured. General L1 component-call emission
and R composition remain open. No removed producer was restored or called.

## C++ cut fallback and preserved per-CPU source facts (2026-10-05)

`link.cpp` consumes M2's unified end-to-end TSV directly, derives complete
diagnostic groups from actual LLVM cut-call inventories, resolves imports with
binary BTF/type versions, and computes dependency/SCC order. No removed Python
producer is restored or called. The fallback adds only admitted functions with
no M3 membership; existing ownership candidates are unchanged. These groups
carry `ownership: unassigned_callgraph_diagnostic` and grant no field authority.
Host controls cover a connected two-member cut, native imports, binary export
BTF, pending versus completed unified outcomes, unchanged M3 groups and missing
unit refusal. Existing C++ binding/refusal and selected-package controls pass.

On the **old 1,031-function f696 cohort**, M2's real-entry census records 784
compiled / 6 stock-loaded functions. All six lack M3 membership; actual LLVM
cut graph discovery yields six singleton diagnostic groups. This is no
ownership gain and no fragmentation improvement. All six linked units now
compile and open with libbpf, using LLVM **18.1.3**, host libbpf **1.3** and
guest libbpf **1.8**. Placement is **6 global / 0 static**, planned duplication
**6 copies / 6 members = 1.0**, explicit scope joins **0**; unmodelled native
effects remain unresolved. No shared member occurs here, so there is no measured
copy-versus-L1 choice.

Three units initially failed codegen because early native-global binding
changed `.data..percpu` to `.ksyms` before U's machine pass could classify it.
The generic fix (`2461a94b`) preserves the original section as LLVM metadata
and consumes it in the existing machine lowering. Early/repeated and normal
late binding emit identical executable bytes in actual Clang/BPF controls;
unclassified gs storage still fails. Rebuilding only those three units restores
codegen from 3/6 to 6/6 and linked admission from 2/6 to 5/6. The initial builds
use I's frozen recipe; the repaired builds substitute the two corrected plugins.
This is a restored linked-form result, not a gain over M2's six admissions.

Four-vCPU / 3-GiB KVM on old matching Linux **7.1.8 #1**, image SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`, load flags
**0**: **5 programs loaded / 5 source functions admitted**, versus the
per-function census's six. Accepted kernel verifier time totals **1,449 us**;
all six attempts total **3,222 us** (single observations). The admitted sources
are `arch_cpu_idle_exit`, `fault_in_kernel_space`, `irq_fpu_usable`,
`ksoftirqd_should_run` and `rcu_is_cpu_rrupt_from_idle`. `vruntime_eligible`
retains the stock rejection: `access beyond struct load_weight at off 0 size
256`, followed by `Caller passes invalid args into func#1`. Its typed export
remains global; no static export retry or verifier weakening is applied.

During this run M2 repinned to **1,015 functions / de109** (`c3cbc63f`). Loading
the **same old-source artifacts** on new Linux **7.1.8 #3**, image SHA-256
`d9246653cfbc2282df8826d84ecb3c3facae8653b8f8c1be0a2b9fe020d33739`, with
non-sleepable L1 flag **1024**, also admits five. The final collection retains
**5 active programs / 5 unique functions**, **5 global / 0 static**, loaded
duplication **5/5 = 1.0**, joins **0**. Accepted verifier time is **1,789 us**;
all six attempts **2,365 us**; accepted object-load wall time **45.652 ms**
includes libbpf resolution/JIT and is not verifier time. This is compatibility
evidence only: no fresh cut, component manifest or compiled metric for the new
cohort is claimed.

Raw `results/lk-cpp-cut-fallback-20261005/`: `kvm-final/` is the old matching
load; `kvm-new-pin-final/` is the retained new-image compatibility collection.
`kvm/` retains an initial unsupported-load-flag harness error on the old image;
it is not a verifier failure. `kvm-stock/` retains initial serial-summary
interleaving; the final harness delays reboot until output drains. No source
function is attached, published or invoked in these load diagnostics.
**Programs loaded 5 / admitted functions 5 / intra- and cross-component costs
unmeasured / linked BusyBox composed 0.** The new 1,015-function matching-image
running count remains unmeasured. The prior 13.4–14.1 ns in-program and
141–149 ns native-boundary references are not new-image measurements.
General L1 component-call emission and a linked R composed round remain open.

## Actual linked typed-export pipeline (2026-10-05)

`build-component.py` orchestrates the existing C++ compiler recipe around
`link.cpp`. C++ selects complete M3 membership, resolves imports, merges units,
chooses member linkage and supplies admission-root/export tables. Python only
runs those tools and reports their output; it does not generate source, IR,
contracts, member sets or bindings. Each selected member receives I's real
native entry/publication once before component assembly and BPF codegen.
The driver preserves C++-selected global members/roots through R's normal
internalization pass and checks the resulting libbpf program names.

Five complete two-member M3 components from the canonical 1,031-function set
were built with I's frozen `results/i-loader-20261005/compiler-config.json`
recipe, LLVM **18.1.3**. Four reach member placement: **8 global / 0 static**;
host object inspection uses libbpf **1.3**, the guest uses **1.8**. The fifth
fails entry emission first. No explicit scope joins are reported in
this sample; unmodelled native effects remain unresolved.

| Component | Actual first outcome |
| --- | --- |
| `struct:cpu_vfs_cap_data` | One ELF opens with two stock fentry programs and two source members |
| `struct:ptdesc` | BPF codegen succeeds; libbpf refuses the still-pending allocator component import |
| `struct:_fpx_sw_bytes` | BPF codegen rejects x86 `{cx}` output constraint |
| `struct:fpu` | BPF codegen rejects x86 `{ax}` input constraint |
| `struct:mmu_gather_batch` | Entry emission refuses `native_argument_count` |

The capability member `get_vfs_caps_from_disk` is reachable from both entries:
planned source copies **3 / 2 unique members = 1.5**. Its body occurs once in
the ELF; loaded duplication and copy-versus-L1 call cost are **unmeasured**.
No placement decision is claimed for that shared member. `ptdesc` resolves
`__alloc_frozen_pages_noprof` to `struct:alloc_context` with its manifest
contract; L1 import emission is still missing, so it must not become a native
kfunc silently. Its host-open refusal is expected, not repaired by BTF recovery.

Extraction did expose a separate compiler bug: LLVM body deletion/module
cloning discard function debug attachments. C++ now preserves outside source
signatures as declaration records, removing definition-only flags/compile-unit
ownership. Actual BPF objects from both extraction paths contain extern FUNC
BTF with the original scalar prototype and open through libbpf. This fix
changes no executable instructions and claims no canonical admission gain.
Import, typed-root, state, scope-policy and dependency/SCC controls pass.

The exact capability ELF was attempted in **four-vCPU / 3-GiB KVM** on pinned
Linux **7.1.8 #1**, image SHA-256
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`, guest libbpf
**1.8**. Native BTF resolution fails on `bpf_ebpfos_component_fault` before any
stock-verifier program attempt. **Programs loaded 0 / admitted functions 0**
for the attempted two-member component. Object-load wall time is **7.999 ms**,
including failed BTF resolution; it is not verifier time. No source execution,
publication or timing was attempted. **Per-call costs unmeasured / linked
BusyBox composed 0; full linked cohort running count unmeasured.**

Raw `results/lk-cpp-entry-cohort-20261005/`: `measured/` holds the five final
builds, `kvm/` the matching-image load, and `per-function-comparison.json` joins
all ten source names to M2's current stock-load census. That census admits
**0/10** of these sources with the per-function recipe; this is context from a
different frozen plugin snapshot, not a paired gain. Earlier failed metadata
and host-open attempts remain recorded. M2 now identifies the same fault
service as the leading resolve hub (546 roots). No removed generator restored,
copied or called. Failed objects and temporary bitcode are removed; one build
directory per component is reused.

## Apply scope member policy without a report flag (2026-10-05)

Caller-held explicit preemption/RCU members previously became static only when
`--scope-joins` was requested. Omitting that diagnostic left the openers global;
their caller then lost the scope effect at the global-function boundary. The
C++ linker now always applies that policy. The report flag only controls the
TSV output. Program roots and typed component exports remain global boundaries;
an unmatched boundary must still fail stock verification. No scope operations
are added, removed, reordered or inlined. Cycles, unequal exits and unmodelled
native effects remain unresolved; this is not a general synchronization proof.

Host controls emit byte-identical BPF objects and equal layout/call tables with
and without the report. Actual I C++ typed-export/admission controls retain the
global boundary while making its caller-held source member static. Existing
scope, typed admission-root and contract/SCC regressions pass; cached inputs
remain intact.

Four-vCPU/3-GiB KVM uses Linux 7.1.8 **#50**, LLVM/Clang **18.1.3**, guest libbpf
**1.8**, image SHA-256
`4e7d8f8565093432028b10a9334622fb469ba7f1b9804608ee88115b7f8640b4`.
The stock verifier admits one two-program object with **four synthetic members:
2 global / 2 static**, confirmed from the loaded program's actual kernel BTF.
It joins **two scope pairs** (one preemption, one RCU), four member copies / four
unique members, duplication **1.0**. Verification wall time is **3.357 ms**
(one observation). Programs loaded: **2 cumulative, 2 active at the summary**.

Fresh ordinary Clang global-opener controls reject with `unmatched attempt to
enable preemption` and `unmatched rcu read unlock`. An unmatched entry using
the static opener still rejects: `BPF_EXIT instruction in main prog cannot be
used inside bpf_preempt_disable-ed region`. Stock limits remain unchanged.
The initial KVM harness successfully loaded the object but incorrectly reused
unrelated fields in its second function-info query and failed before confirming
BTF policy. That failure remains in kvm/; kvm-final/ corrects the query and
passes all positive/negative controls. Raw `results/lk-cpp-scope-policy-20261005/`.

**Admission only; no fixture execution or new per-call cost measured. Linked
BusyBox composed count/gain 0; full linked canonical count unmeasured.** These
fixture members do not add to the BusyBox cohort. The older direct-slot
body-inclusive costs remain a different image/fixture observation, not this run.
No deleted generator was restored, copied or called.

## Bind native data before unit merging (2026-10-05)

The twelve multi-member M3 components whose entire member sets lie in the pinned
1,031-function cohort were assembled from R's retained C++ cut units. These have
35 member occurrences. Initially three components linked (six occurrences), six
refused duplicated writable Linux globals and three refused component contracts.
The state refusals are correct: copying `sigqueue_cachep`, `init_mm`, etc. into
separate BPF data maps would change Linux object identity.

`link.cpp` now runs an optional standard LLVM per-unit pipeline in memory before
duplicate-state checks and merging. `--unit-pass-plugin` loads the owning workstream's
C++ compiler plugin; `--unit-passes` selects its normal LLVM pipeline. Applying
I's `d02a7f66` native-global pass converts the matching live objects into typed
`.ksyms` declarations before assembly. Input units stay unchanged; unbound
writable duplicates still refuse. No source/IR parser, Python product generator,
ELF patch or verifier change is involved.

All six duplicate-state first failures disappear. Five of twelve components now
link (ten member occurrences); the remaining seven refuse four shared-type
version mismatches and three ambiguous export owners. The full manifest and
full selected member sets are retained, with no native fallback for refused
component imports. These are library-IR assembly diagnostics without compiled
entries, BPF codegen or verifier admission, not a unified cohort result.

LLVM/Clang 18.1.3 host controls pass: actual C++ U cuts retain their input bytes;
the emitted BPF ELF has one undefined state symbol with correctly sized extern
BTF VAR; eighteen native result cases see live state updates. Omitted state
binding refuses. Existing constant, admission-root and contract/SCC controls
pass. Raw `results/lk-cpp-canonical-components-20261005/` contains both canonical
attempt tables, command logs and host controls. No removed generator used.

**No fresh KVM programs loaded; admissions/costs and full linked BusyBox composed
count unmeasured.** Latest retained fixture: 2 active/6 cumulative programs,
3 global/0 static admitted/executed members, duplication 4/3; body-inclusive
native/owned/borrowed costs 2.77/18.75/18.48 ns, BusyBox composed 0. General L1
component-import emission and the unified component run remain unfinished.

## Coalesce immutable aggregate data across units (2026-10-05)

Identical Clang named-struct constants previously failed unit assembly with
`component unit data type mismatch`: each parsed unit had a different struct
identity, and its initializer could reference a different LLVM instance of the
same symbol. The C++ linker now compares layouts and uses LLVM's constant mapper
to compare initializers in the destination's type/name space. GEP expressions,
their flags/indices, nested values and referenced symbols remain significant.
Ordinary LLVM linking coalesces matching constants. Duplicate writable data
still refuses even when its initializer is equal; native-state rebinding is
unchanged. No text/bytecode rewrite or verifier change is involved.

LLVM/Clang 18.1.3 host source and actual C++ U-cut controls pass twenty native
result cases. Aggregate constants referencing another constant coalesce to one
ELF object symbol each. Changed fields, values, GEP offsets, symbols and writable
definitions refuse. Existing unit ABI/state, legacy entry and typed admission-root
controls pass; admission-current/ also passes with the rebuilt publication pass
from `fbf1d53a` (standard subprogram text). Raw
`results/lk-cpp-unit-constants-20261005/`: before/ records the
original type-identity rejection; after/ lacks the host fixture's PIC setting;
after-final/ records an invalid negative initializer. Both harness issues are
corrected in final/. No removed generator was restored, copied or called.

**No fresh KVM programs loaded; admitted functions/costs not remeasured; full
linked BusyBox composed count unmeasured.** Latest retained fixture: 2 active/
6 cumulative programs, 3 admitted/executed global members (0 static), duplication
4/3; TSC body-inclusive costs 2.77/18.75/18.48 ns native/owned/borrowed, BusyBox
composed 0. This host linker fix establishes no canonical running-count gain.

## Link typed exports with stock admission roots (2026-10-05)

I's new C++ publication pass emits `ebpfos_program` plus a native typed export.
LK previously discarded the admission root during unit assembly; libbpf saw the
typed exports as programs in `.text.ebpfos.entry`. LK now retains and namespaces
both functions, keeps their contract references equal, and selects the tracing
root as the program entry. Typed exports remain global subprograms with native
signatures; source member policy remains global/static. Renamed typed exports
also get their actual names in BTF, fixing an observed binary BTF lookup failure.
Unused private members' roots/wrappers are excluded. `--entry-pairs-out` supplies
source/program/typed-export names for I/R/S loader integration; stale contracts
refuse. Root bodies, native signatures and verifier semantics are unchanged.

LLVM/Clang 18.1.3 host controls use actual C++ U cuts and I entry/publication
passes. Libbpf opens one ELF with two `fentry` programs, two distinct global typed
exports and one shared source member body. Actual BTF retains native returns and
named parameters. Ten host native-result cases pass, including wide long values;
static source-member policy keeps typed exports global. Whole-module re-extraction
retains the same pairs. Legacy context, resumable and import-effects controls pass.
Raw `results/lk-cpp-admission-units-20261005/`: before/ records dropped roots;
paired/ records the intermediate BTF-name issue; artifact-final/ retains final
ELF controls. No removed generator was restored, copied or called.

**No fresh KVM programs loaded; admitted functions and costs not remeasured;
full linked BusyBox composed count unmeasured.** Latest retained fixture:
2 active/6 cumulative programs, 3 admitted/executed global members (0 static),
duplication 4/3; TSC body-inclusive 2.77/18.75/18.48 ns native/owned/borrowed,
BusyBox composed 0. Two parsed programs in this host test are not two admissions
or source takeovers; no canonical running-count gain is established.

## Preserve component import effects through optimization (2026-10-05)

Resolved imports already cleared inferred native purity from function attributes,
but call sites between component members could retain `memory(none)`. An actual
Clang fixture demonstrated LLVM O2 deleting one of two member calls even though
that member now reached a pending component import. The C++ linker now clears
these stale effects from ordinary calls too, including the explicit bridge
diagnostic. Intrinsics retain their fixed semantics, native-only modules retain
their optimization facts, and ABI attributes/contracts remain unchanged.

LLVM/Clang 18.1.3 source and actual C++ U-cut controls both retain two member
calls through O2 and preserve the typed import. The native-only control still
eliminates the unused pure call. Existing import ABI/refusal, counted-native and
aggregate-unit controls pass. Raw `results/lk-cpp-import-effects-20261005/`.
An intermediate harness reused its input path for linked output, invalidating
the native-only control; final/ fixes that path and preserves raw Clang input.
The old optimizer failure remains independently recorded in before/.
No removed generator was restored or called. Deleted LK's obsolete 2.1 GB
diagnostic kernel source/build; recorded execution results remain available.

**No fresh KVM loads, admissions or costs; full linked canonical composed count
unmeasured.** Latest retained fixture: 2 active/6 cumulative programs, 3 admitted/
executed global members (0 static), duplication 4/3; TSC body-inclusive costs
2.77/18.75/18.48 ns native/owned/borrowed, BusyBox composed 0. This host compiler
fix establishes no canonical running-count gain.

## Merge equivalent aggregate unit ABIs (2026-10-05)

Clang-generated units with the same `byval(struct payload)` signature previously
failed `component unit ABI mismatch: shared`: parsing each unit in one LLVM
context creates distinct identified-struct identities. The C++ linker now checks
their complete IR shapes and typed storage attributes before ordinary LLVM type
remapping. Fields, packing, dimensions, calling conventions, extension attributes
and storage alignment still have to match. Import BTF/type-version checks and
stock verifier semantics are unchanged; opaque pointers supply no pointee proof.

LLVM/Clang 18.1.3 host controls pass twenty native-result cases across source units
and actual C++ U-cut units. Cut aggregate calls restore to local members. Different
field widths, packing and size refuse; existing import ABI and compiled-entry
unit controls pass. Raw `results/lk-cpp-unit-types-20261005/`. The first packing
negative used three longs with no removable padding and did not change the IR
ABI; the corrected test uses a padded struct. This harness correction and the
original identity rejection are retained separately. No removed generator or
source/IR regex product path was used.

**No fresh KVM programs loaded; admissions and costs not remeasured; full linked
BusyBox composed count unmeasured.** Latest retained scalar fixture: 2 active/6
cumulative programs, 3 admitted/executed global members (0 static), duplication
4/3; TSC body-inclusive native/owned/borrowed costs 2.77/18.75/18.48 ns, BusyBox
composed 0. This host fix establishes no canonical running-count gain.

## Preserve import calling ABIs (2026-10-05)

Code inspection found that cross-component cut binding compared LLVM function
types/calling conventions but omitted ABI attributes, and a declaration recreated
from a cut call lost those attributes. The C++ resolver now uses the same ABI
comparison as member assembly, with compiler-owned storage alignment included.
Recreated declarations retain sign/zero extension, register and storage passing
attributes from the call, without inferred native purity promises. Named imports
undergo the same check; BTF signatures and type versions are still compared.

LLVM/Clang 18.1.3 host controls use actual C++ U cuts and binary BTF for signed-char
and 24-byte by-value aggregate signatures. Existing, recreated and named imports
preserve the real attributes; return/argument extension and storage-alignment
mismatches refuse. Actual U/I pending-component/counted-native separation, source
unit assembly and manifest planning also pass. Raw:
`results/lk-cpp-import-abi-20261005/{actual-final,cut-final,units,plan}`. The initial
fixture used invalid LLVM attribute placement and another harness omitted the
native-BTF input; their failures are retained and do not establish old ABI behavior.
No source/IR regex, removed generator or post-codegen rewrite was used.

**No fresh KVM programs loaded; admissions/call costs not remeasured; canonical
composed count unmeasured and running gain zero.** Latest retained scalar fixture
remains 2 active/6 cumulative programs, 3 admitted/executed global members,
duplication 4/3 and TSC body-inclusive costs 2.77/18.75/18.48 ns
native/owned/borrowed, BusyBox composed zero. General L1 contract-call marshalling
and publication, and full linked-cohort execution remain unfinished. The compiler
keeps native calling ABIs here; this step does not impose a scalar-only contract.

## Resolve exports separately from membership (2026-10-05)

The C++ planner previously treated every component containing a symbol as a
possible exporter. A private copy therefore rejected a valid import with
`ambiguous_export_owner`, even when only one component exported that function.
It now indexes explicit exports for binding and retains membership for ownership
and census selection. Private-only imports refuse; they never become an unowned
native fallback. Multiple real exports and BTF/type-version mismatches remain
refused. Selected packages additionally require the callable entry-table symbol.
SCC load order and reverse importer records follow the resolved exports.

The recorded failing fixture now resolves its two imports of `foo` to the sole
exporter while reporting the overlapping member as ambiguous ownership. The
actual C++ U cut + I dispatch control retains the pending component call and
counts its separate native import. Missing exports, binary BTF mismatches and
private package interfaces without entries are refused. Existing manifest,
binary-image and selected-package tests pass. Raw:
`results/lk-cpp-export-owners-20261005/`.

M3's current 1,605-component plan is entirely equal to its recorded output:
5,238 resolved bindings, 5,670 refused, 19,133 native candidates and 1,272 SCC
dependency groups. This manifest currently exports every member, so the rule
does not move its counts. **No fresh KVM programs loaded; admission and call
costs not remeasured; unified BusyBox running count still unmeasured, gain zero.**
Latest retained scalar fixture has 2 active/6 cumulative programs, 3 admitted/
executed global members, duplication 4/3 and TSC body-inclusive costs
2.77/18.75/18.48 ns native/owned/borrowed; its BusyBox composed count is zero.
No removed Python generator was restored or called. Full-cohort component
assembly and general L1 contract-call emission/publication remain unfinished.

## Resumable C++ units (2026-10-05)

P's actual loop pass deletes the native-ABI source function after moving its
checkpointed implementation behind the entry. LK previously refused that unit
with `missing unit root definition: retry`; raw failure is retained in
`results/lk-cpp-resumable-20261005/before/`. P now supplies structured LLVM records
for the entry-only source and private implementation. LK folds only that compiler
helper with LLVM's ordinary inliner, preserves the checkpoint services and entry
contract, and reports `entry_context` instead of an independent global member.
Other source members retain global/static non-inlined policy. Ordinary callers
and non-export placement refuse: they cannot propagate a yielded result to L1.

Clang/LLVM 18.1.3 controls use the real C++ entry, slot and loop passes: two linked
entries, 224 host native differential cases over 1/63/64/65/128/129/1024 iterations,
final-only results, whole-module and already-inlined unit inputs, ordinary-caller
refusal and normal BPF codegen pass. Existing unit/entry/manifest controls and P's
3,000 native cases also pass. Raw `results/lk-cpp-resumable-20261005/after/` and
`loop-native.log`. **Resumable KVM admission/re-entry remains unmeasured.**

The existing scalar slot fixture was rerun on the unchanged S image, four vCPUs,
Linux 7.1.8 **#43**, LLVM 18.1.3 and libbpf v1.8. Raw
`results/lk-cpp-resumable-20261005/slots-kvm/` includes logs and `summary.json`.
**2 active / 6 cumulative programs; 3 admitted/executed fixture members (3 global /
0 static); duplication 4/3; initial verification 1,580 us / all epochs 3,992 us.**
Replacement/rollback pass. TSC stays selected; 31 samples after two warmups give
medians **2.77 ns native / 18.75 ns owned L1 / 18.48 ns caller-held RCU**, including
the body and clock/loop amortization. No isolated intra/cross-component cost or
dynamic placement result. **BusyBox composed count/gain zero.** M2's current
13-candidate compiler checkpoint has no completed canonical guest; this handoff
does not fix its dominant unavailable-import-authority cluster. No deleted Python
generator was restored or called. The previous scalar run's raw console also
shows #43; the earlier #41 build label below was incorrect and is corrected.

## C++ scalar entries through L1 in KVM (2026-10-05)

I's committed scalar slot emitter exposed two linking bugs. Merging licenses as
ordinary linkonce constants let GlobalDCE delete the GPL marker. Also, cloned
entry debug scopes lost retained parameter names: the stock kernel rejected BTF
with `Invalid arg#1`, then libbpf discarded optional BTF. C++ now keeps license
load metadata and explicitly retains generated entry parameters with their
existing types. No signature/body/bytecode/verifier rule is rewritten.

`test-slots.py` only orchestrates the C++ U cut, R entry emitter, I context-slot
emitter, LK unit merge and ordinary BPF backend. Input uses S's unchanged scalar
measurement body, not Linux-function substitution. The new C runner requires
accepted kernel BTF, seals/publishes both entries as one two-role bundle, and
calls it through S's existing native L1 slot device. It changes no kernel code.

Four-vCPU/3-GiB KVM, **Linux 7.1.8 #43**, Clang/LLVM **18.1.3**, loading libbpf
**v1.8** (host-open control uses system libbpf 1.3). Image SHA-256
`9326bffde436e8dbe13652083b94e1cbad21a2f5f8a2339f890fa4a19e6ccaf7`.
Raw: `results/lk-cpp-slots-20261005/kvm-reload/`, failures under the same run's
`host-before/`, `kvm/`, `kvm-fixed/`, `kvm-final/` and `kvm-epochs/`.

- **2 active / 6 cumulative programs loaded**, one two-entry object per epoch.
- **3 fixture members admitted and executed, 3 global / 0 static**. Actual
  kernel function info reports three functions per entry; the helper appears
  once in each entry program. **4 member copies / 3 unique members = 1.333**
  duplication per live object. Entry JIT sizes are **106/109 bytes**.
- Stock verifier times **163/136 us** initially (**299 us**), **849 us** across
  all six loads. These are individual fixture observations, not cohort timing.
- Matching result, no native imports; stale epoch rejection, replacement and
  explicit rollback pass. Admission grants and sealed program identities are
  single-use: each exporter epoch reloads the same compiled artifact. The native
  slot caller keeps its handle; no importer reload is exercised here.
- HPET remains selected, watchdog enabled. With two warmups discarded, 31
  alternating samples of 1,024 calls have medians **18.44 ns native helper**,
  **34.66 ns L1 owned entry**, **34.49 ns caller-held RCU entry**. These include
  the body and loop/clock amortization, including two in-program calls in the
  component path. They are not isolated call costs or a comparison to S's TSC
  measurements. Cross-component and shared-member dynamic-choice costs were
  not remeasured.

**BusyBox composed gain: zero; fixture composed BusyBox count: zero.** No new
1,031-function linked admission census, joined scope pair or Linux member-policy
result. Historical Linux subset remains 29 active/32 cumulative loads, 30 admitted,
28 initially composed, 3 global/11 static linked members, duplication 1.071 and
50–60/960–1,170 ns intra/cross call-plus-helper. Product cross-component L1 contract
lowering/publication remains unfinished; the removed Python generators stay gone.

## Assemble C++ per-function units (2026-10-05)

`link.cpp --units TSV` replaces the interrupted Python-dependent preparation
prototype with LLVM C++ assembly. It reads `function,unit` columns itself, chooses
each member's own cached definition, namespaces compiled entries, and restores
same-component native-cut calls to local subprogram calls. Native address, actual
LLVM type/calling convention and ABI attributes must agree. Outside imports still
use manifest contracts or counted U/I transitions. Identical constant data can
merge; duplicate writable definitions require state binding and are refused.
Native and context entry metadata/sections survive, with stale inventories pruned.
No removed generator was restored or called.

Clang/LLVM **18.1.3** host controls use the actual C++ U cut and R entry emitter:
three members, two published entries, one shared LLVM/BPF ELF helper body used at
three call sites. Default global and selected static linkage both pass; host
native calls return 218/110. Missing units, duplicate rows, stale addresses,
source ABI disagreements and duplicated mutable state refuse. Context-entry
metadata also survives assembly and BPF codegen. Raw:
`results/lk-cpp-units-20261005/`.

The recorded Linux VMA subgroup (`can_vma_merge_left`, `can_vma_merge_right`,
`is_mergeable_anon_vma`) links from three existing U units after C++ entry emission,
against the canonical matching-image BTF/native ABI. Two exports retain entries;
the helper's unused standalone entry is discarded. Both helper calls become
local, and R's retained C++ lowering produces one object with **five global ELF
functions: three members/two entries**. R's final native entry-ABI validation
passes. The first, pre-lowering backend failure (`Not supported instr: <MCInst
26>`) remains in `linux-vma/llc.log`; the lowered backend succeeds. Preserve all
selected entries/global members in internalization when integrating this stage.

**No fresh KVM run or unified running-count gain.** This host subgroup is not the
full M3/cohort manifest or an admission census. Historical measured counts remain
**29 active / 32 cumulative component programs loaded**, **30 admitted source
functions**, **28 initially composed**, with 14 linked members (**3 global / 11
static**), duplication **15/14 = 1.071**, one scope pair joined/zero admitted.
Historical intra/cross call-plus-helper medians remain **50–60 / 960–1,170 ns**;
no new per-call timing, verification time or paired-scope result. Independent R
composed gain is **zero**. L1 contract-call emission/publication remains unfinished.

## Resolve imports after the native cut (2026-10-05)

Actual U splitter output reproduces a linker boundary defect: a manifest-resolved
import's declaration has no uses, because its calls are constant native addresses
with `ebpfos.indirect.targets` records. The preceding C++ linker consequently left
the calls native, bypassing the component contract and future exporter rebinding.
`link.cpp` now consumes the call records before I's dispatch/private ABI passes.
It resolves single-target direct-native component calls after matching the native
address table and LLVM declaration/call ABI, recreates a pruned typed declaration
if needed, and annotates the call/declaration with the pending L1 contract.
Refused contracts reject these call sites as well. Dynamic/multiple-target
component candidates remain explicit typed-entry-lowering refusals.

Resolved calls lose the native dispatch inventory, and their declarations lose
`.ksyms`. This prevents I from restoring native dispatch and libbpf from accepting
an unresolved component as an uncounted native kfunc. Native-only imports keep
U/I's counted path. No callee body, status substitute or private ABI conversion
is emitted; the compiler's L1 entry lowering remains necessary.

Clang/LLVM **18.1.3** host controls use the actual U splitter, I dispatch plugin,
binary native BTF and a baseline executable from `5eccefb6`. They reproduce the
old constant-address component call, verify the new pending edge alongside a
counted native-only import, and reject stale/absent addresses, signature contracts,
LLVM ABI mismatches and unsupported indirect inventories. A separate scalar BPF
fixture with a pending component is refused by stock libbpf **1.3.0** open:
`failed to find BTF for extern 'foo' [5] section: -2`. It does not load or admit.
Manifest/image/package controls pass. Raw: `results/lk-cpp-cut-imports-20261005/`.

No new KVM run or end-to-end running gain. Retained LK historical metrics:
**29 active / 32 cumulative component programs**, **30 admitted**, **28 initially
composed**, 14 linked members (3 global / 11 static), duplication **1.071**;
**50–60 ns copied / 960–1,170 ns L1** call-plus-helper medians; one native scope
pair joined / zero admitted. R's direct-entry round remains unmeasured; this fix
is not a claimed gain over its historical 31 composed / 29 exercised diagnostic.

## Selected-package planning and ELF checks in C++ (2026-10-05)

The historical `package-plan.py` still imported deleted `component_link/plan.py`.
`link.cpp --packages FILE --plan-out JSON` now reads selected package directories,
entry/member tables, interface contracts and component type versions itself. It
uses the same C++ symbol/type/version binding and dependency-first SCC planner.
Only published entries are binding targets; copies of a private member in several
packages do not create competing exports. Unbound/local imports, duplicate
exports and contract mismatches stop planning. The report includes each package's
entry/member inventory and load indexes. Cycles remain stub-first schedules;
replacement rebinds the exporter rather than reloading importers.

With `--image-btf`, C++ also checks actual member/import-bridge ELF BTF, source
interface/shared versions against the supplied image, and the observed private
void/status-output ABI. That diagnostic must preserve every source argument and
exactly one writable output pointing to the signed 32-bit `status` field at offset
zero; other/private unknown forms are refused. The Python module now only writes
the directory list, invokes C++, and reads JSON. It imports neither the deleted
planner nor the regex-based BTF/member parsers. The historical bundle runner saves
the checked C++ report. Its generated/ftrace execution path remains historical.

Clang/LLVM **18.1.3** host controls pass for selected exports versus copied members,
cyclic load order, unbound/local imports, unequal contracts, actual bridge/member
signatures, bool encoding, missing member contracts and status-layout/argument
refusals. Prior manifest/image controls pass. The retained three-member/two-entry
VMA package passes the ELF/image check against frozen #15 vmlinux. Checking the
old eleven-package list stops at deleted package-0 inputs; that raw failure is
preserved, with no full-collection check claimed. Raw diagnostics:
`results/lk-cpp-packages-20261005/`. The old import test also failed on a deleted
route-generator dependency; its raw failure is retained. `test-imports.py` now
orchestrates the C++ binary controls instead. No new KVM run, admission or timing.

Retained KVM metrics: **29 active / 32 cumulative component programs**, **30
admitted sources**, **28 initially composed**; 14 linked members (3 global / 11
static), duplication **15/14 = 1.071**, one native scope pair joined / zero
admitted. Historical call-plus-helper medians remain **50–60 ns copied /
960–1,170 ns L1**. Independent R end-to-end running-count gain: **zero**. The
compiler's L1 context/status entry lowering and full linked cohort remain open.

## Preserve the C++ compiler's component entries (2026-10-05)

An actual R entry-plugin fixture reproduced a linker defect: manifest
extraction discarded the generated entry bodies while retaining named LLVM
metadata advertising them. `link.cpp --compiled-entries` now resolves source
symbols from `ebpfos.route.entry`, selects the manifest's exports, keeps those
existing entry definitions, and refuses missing exports. Extraction prunes
stale `ebpfos.route.entries` records even in library mode. `--entries-out`
emits the source-symbol/entry/member-policy table directly in C++. Internal
members need no standalone entry. No IR/source regex, second wrapper,
Linux-body rewrite, ABI adaptation or verifier change is involved.

Host controls use R's real `route_entry.so`, binary native BTF and Clang/LLVM
**18.1.3**. Two selected exports retain their native C entry ABI; a helper
shared by both entries has **one LLVM / one BPF ELF body**, including two
call sites in one caller. Actual BPF ELF symbols retain global entries/static
helper. The direct-call layout reports the helper reaching two entries;
this is not a loaded JIT duplication measurement. Native host invocation
returns the expected values. Entry-free internal-member and missing-export
controls pass, as do the prior manifest, image-BTF and linkage/layout tests.
Raw baseline defect and checks: `results/lk-cpp-entries-20261005/`.

**M3 manifest limitation:** all **1,605** current components have identical
member and export sets. The new entry selection honors that data; it does
not reduce the cohort's program count by silently dropping advertised
exports. The refinement needed is the component's actual entry/export set.
The pinned 1,031-row diagnostic plan remains 328 uniquely assigned / 256
ambiguous / 447 unassigned, with census counts 855 compiled / 140 admitted.

**S/R ABI boundary:** S's committed `02127388` L1 slot entry takes a
verifier-checked C context and `u32` status; R's compiler-emitted native entry
IR still needs native-signature lowering to that contract. Keeping the
metadata and bodies does not establish that transport, admission or live
publication. No new KVM run/composed gain. Retained LK diagnostic subset:
**29 active / 32 cumulative component programs**, 18 observers, **30 admitted
(14 linked: 3 global / 11 static)**, **28 initially exercised**, duplication
**1.071**; **50–60 / 960–1,170 ns** historical call-plus-helper medians.
S's separate #34 tiny-body fixture measures **19.336 ns direct slot / 3.125 ns
linked**, not this Linux subset's cross-component calls. Native scope pairs
remain one joined / zero admitted. Independent R running-count gain: **zero**.

## Manifest planning moved into the C++ linker (2026-10-05)

Follow-up: `--image-btf` restores the old package planner's loading-image
contract check in C++, using M3's committed `BtfModel` and libbpf C API.
Otherwise resolved bindings are refused if the supplied image has a missing
or different BTF function prototype, different callable interface type
versions, or unavailable/unequal shared read/write layout versions. The
decision reaches actual LLVM import extraction; a stale component import is
not converted to a native call. BTF IDs are ignored across images. This
protects the previously observed stale native signature/layout boundary.

Binary-BTF host controls pass for matching contracts, changed return width,
missing functions, same-width bool/unsigned-byte encoding disagreement,
interface field offsets and shared state layouts. Manifest-only tests and
existing IR/linkage/layout tests still pass. On the retained #15 loading
vmlinux, **all 5,238** previously resolved bindings pass the actual-image
check (**zero new refusals**); the census/ownership/SCC counts below are
unchanged. Raw `results/lk-cpp-image-20261005/` contains the checked plan and
logs. This verifies supplied-image contracts, not the final ELF, a runtime
binding, admission or composed execution. No new KVM run or call timing;
historical metrics remain **29 active / 32 cumulative component programs**,
18 observers, **30 admitted**, **28 initially exercised**, duplication 1.071;
**50–60 / 960–1,170 ns** retained call-plus-helper medians. New R running gain:
**zero**.

`tools/componentizer/component_link/link.cpp` now owns the removed `plan.py`
logic: member ownership/census joins, import/export symbol and BTF prototype
matching, interface and shared read/write type-version checks, reverse
dependencies and dependency-first Tarjan SCCs. It accepts JSON/gzip directly.
`--component` selects all manifest members without a Python-generated list.
The plan-only schema and diagnostics are preserved. Native candidates still
require counted U binding; SCC schedules describe stub-first load/bind/publish,
not an implemented runtime cycle or admission proof.

IR imports with refused contracts stop linking. Resolved outside declarations
and direct calls carry `ebpfos.component.import` binding-record metadata;
component ID and the full SCC schedule are module metadata. No exporter body
is copied. The linker's native-address pass skips resolved component imports,
and its historical placeholder generator refuses them. They remain typed
unresolved calls pending the C++ L1 entry compiler; no new direct-entry load,
publication, loaded-program BTF validation or epoch replacement is claimed here.
Replacement's reverse dependency list is informational: L1 rebinds the
exporter handle rather than reloading importers.

Host checks on Clang/LLVM **18.1.3** pass: existing IR/linkage/layout fixtures,
thirteen contract refusal controls, an SCC cycle, census-independent member
retention and separation of component/native imports. A test-only in-memory
oracle from the deleted planner's git history confirms **exact full-plan
parity** for the same current M3 manifest and pinned cut census. No Python
producer was restored; the ordinary tests are self-contained. Raw diagnostics:
`results/lk-cpp-plan-20261005/`.

On **1,031** rows, the retained census is **855 compiled / 140 admitted**.
Planning assigns **328 uniquely / 256 ambiguously / 447 unassigned**, in **107**
selected component candidates. The complete **1,605-component** manifest yields
**5,238 bindings / 5,670 refusals / 19,133 native candidates**, with **1,272 SCCs,
12 cyclic**. Every resolved dependency obeys the emitted order. These counts
are neither new linked admissions nor composed gains.

The interrupted prepared-unit C++ prototype and its proposed integration
instructions were reverted because its preparation producers were removed.
Its completed guest evidence below remains. **No new KVM run or call timing**
in this planner port. Retained historical subset: **29 active / 32 cumulative
component loads**, 18 observers, **30 admitted (14 linked: 3 global / 11 static)**,
**28 initially confirmed composed** (28/29/27/28 across epochs), duplication
**15/14 = 1.071**. Retained call-plus-helper medians **50–60 ns copied /
960–1,170 ns L1** are not pure call cost or measurements of the new direct entry;
S's different-path references remain **13.4–14.1 / 141–149 ns**. Paired native
scopes: **one joined / zero admitted**, retained. Independent R running gain
from this host-only port: **zero**.

## Historical prepared-unit subset before the toolchain split (2026-10-05)

An uncommitted C++ prepared-unit prototype consumed R's real-entry
LLVM units before native address binding, indirect dispatch and ABI lowering.
It promoted selected source identities for LLVM linking, namespaced the
generated entries, retained one GPL marker and restored selected `direct-native`
imports to ordinary member calls. It refused actual call/member type or calling
convention mismatches. Outside imports retained their metadata for counted native
lowering. Internal members had no independent entry requirement. This provided
a component-link stage without extracting/recompiling Linux source a second
time. That prototype was reverted after the Python preparation path was removed;
the execution below predates that decision. Host controls covered two call
sites/one callee definition, an internal member without an entry, native import
retention and ABI mismatch refusals.

R's actual preparation routine prepared `can_vma_merge_left`,
`can_vma_merge_right` and `is_mergeable_anon_vma` once each, using matching
thirty-provider accessors. The linker restores both helper imports, drops its
standalone entry and emits one object containing two entry programs. The
previously measured static policy is retained for all three source members.
Each member appears once in LLVM IR; the helper is copied once into each loaded
entry program. No kernel body, verifier analysis or budget changed.

Four-vCPU/3-GiB KVM, Linux **7.1.8 #15**, Clang/LLVM **18.1.3**, frozen image
`edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`,
composes that object with the ten other linked packages and sixteen R providers:

- **29 active / 32 cumulative component loads**, plus **18 observer loads**;
  **30 admitted**, including **14 linked (three global / eleven static)**.
- **28 / 29 / 27 / 28** distinct source functions confirmed across initial,
  replacement, stale refusal and rollback. All fourteen linked members execute
  in every phase. Entry calls **801 / 932 / 855 / 895**; VMA entries receive
  **30 / 18** calls each phase, with their internal helper observed.
- Equal 32-byte output, zero fallbacks/native imports; epoch tests pass with
  **zero importer reloads**. Initial linked verification **26.920 ms**, all
  linked epoch loads **31.915 ms**; single observations, not a speedup claim.
- **15 copies / duplication 1.071**, **4,331 source JIT bytes**. The VMA helper
  remains two copies **626 + 617 = 1,243 bytes**, matching the prior path.

Raw `results/lk-prepared-20261005/` contains prepared-unit records, restored
call graph, compiler/driver logs, actual loaded layout and guest summaries.
A final driver copy initially attempted an absent optional candidate contract;
the emitted object and required interfaces were complete. That setup failure
and correction remain recorded. Intermediate own IR/assembly was removed;
prepared inputs and the final module remain in one reusable build directory.

**Independent R running-count gain is zero.** Its unified first preparation
table now covers all 1,031 roots: **984 prepared / 26 real-entry ABI failures /
19 BTF-signature failures / two lowering failures**. It has not yet completed
codegen and one all-accepted KVM round. The largest current entry cluster is
source/native BTF ABI disagreement; this linker deliberately does not adapt
those interfaces. The proposed Python finish-stage integration is superseded
by C++ entry compilation and direct L1 publication.
The current guest is a controlled matching-image subset, not that unified round.

The retained comparison remains 14/14 linked versus 14/14 individual selected
admissions. No fresh call timing: separate-image **50–60 ns copied /
960–1,170 ns L1** call-plus-helper medians; S's different-path references are
**13.4–14.1 / 141–149 ns**. Native scope pairs remain **one physically joined /
zero admitted**, retained. Full linked-cohort execution and updated typed-import
timing remain open.

## Compiler-private member ABI, unified-pipeline handoff (2026-10-05)

`route.py`, `cohort.py` and localized retries accept `--abi-debug-plugin`.
I's committed `dedac4ba` metadata pass runs after linkage selection, before
codegen. Native source/export interfaces retain their original BTF signatures
and M3 type versions. An internal member may carry a compiler-generated
status-output pointer: its executable LLVM prototype records that lowering,
and binding checks the actual ELF's original argument types and full output
layout. The implemented adapter handles void results with one signed 32-bit
status field. Other altered ABIs remain refused. Host negative controls cover
changed arguments, extra arguments, layout, signedness and missing adapters.

Both previously lost members, `mm_free_global_asid` and
`special_mapping_close`, now admit with valid kernel BTF. Their global forms
retain stock argument-bound failures (struct sizes 1,216 / 192); localized
static retries pass. Their source `.text` bytes match the earlier failed-BTF
objects. This is **2/2 complete linked admissions**, bringing the selected
comparison to **14/14 linked**, against the previous same-image **14/14
ordinary per-function loads**. The ordinary baseline is retained, not rerun.

Four-vCPU/3-GiB KVM, Linux **7.1.8 #15**, Clang/LLVM **18.1.3**, frozen image
`edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`:

- **11 linked objects / 13 entry programs**, beside 16 unchanged R providers;
  **29 active / 32 cumulative component loads**, plus **18 observer loads**.
- **30 admitted functions**, **14 linked: three global / eleven static**.
  **15 copies / duplication 1.071**, **4,331 source JIT bytes**. Shared VMA
  helper placement remains two copies, 626 + 617 = **1,243 bytes**.
- **28 distinct functions confirmed executing in each epoch**, including the
  internal helper once; all fourteen linked members run. Entry calls are
  **1,385 / 1,335 / 1,427 / 1,390**. The new linked providers receive six /
  eighteen calls each epoch, respectively.
- Equal 32-byte native/compiled BusyBox output, zero fallbacks/native imports;
  stateless replacement, stale refusal and rollback pass with **zero importer
  reloads**. Initial linked verification **45.466 ms**, all linked epoch
  loads **50.053 ms**, single observations without a speedup claim.

Raw: `results/lk-abi-20261005/`, including rejected global loads, accepted
static loads, compiler logs, executable-text comparison, `composed/console.log`
and summaries. This matching thirty-provider collection closes two linker
losses; **independent gain in R's running count is zero**. R's latest separate
published result is 31 composed / 29 exercised on image `2b4f7a8c…`.

R's unified pipeline is migrating; no completed full-cohort round or first-stage
failure table was available during this step. Its generated signature inventory
has **1,012 candidates / 19 unavailable**; the updated LK placement plan has
**208 groups** on all 1,031 pinned names (`unified-plan.json`). These are
signature candidates, not admissions. The next priority comes from that
pipeline's first linker/loader failure cluster and its end-to-end running count.
The old census-plus-route subset comparison is diagnostic.

No fresh call timing. Retain separate-image call-plus-helper medians **50–60 ns
copied / 960–1,170 ns L1**, and S's different-path **13.4–14.1 ns in-program /
141–149 ns native boundary** references. Native scope evidence remains **one
pair physically joined / zero admitted**, not rerun. Full linked-cohort
composition, native IRQ cycles and updated typed-import timing remain open.

## Refreshed thirty-provider collection (2026-10-05)

`route.py` and the census accept `--source-ir` and `--indirect-plugin`, so
I's whole-kernel candidate metadata is attached before component extraction.
The same generic dispatch pass then lowers member calls. This matters for
`special_mapping_close`: canonical IR alone retains `callx r3` and LLVM 18
refuses object emission; the annotated input compiles without a register call.
No source body is hand-rewritten and no call instruction is hidden.

Two new linked candidates, `mm_free_global_asid` and `special_mapping_close`,
compile but **neither is admitted as a component**. Native kernel BTF rejects
`FUNC ... Invalid arg#2`: the generated fault-result parameter lacks a name.
Libbpf treats BTF as optional and both stock program loads succeed (0.470 /
0.494 ms verification), but the component loader refuses missing member BTF.
Those loads are not global-member admissions; the complete-object result is
**0/2**. R's existing per-function providers remain in the collection. A
metadata repair must retain the actual lowered prototype, including its
result parameter; signature checks are not relaxed here.

All nine previously admitted linked packages are recompiled for the current
R image, with refreshed native addresses and KOperation IDs. Four-vCPU/3-GiB
KVM on Linux **7.1.8 #15**, Clang/LLVM **18.1.3**, image
`edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`,
confirms:

- **29 active / 32 cumulative component programs**, plus **16 cumulative
  diagnostic fentry observers**. Nine linked objects contain eleven entry
  programs; 18 unchanged R providers supply the remainder. Keeping the VMA
  helper internal saves one active program against R's thirty-provider layout.
- **30 admitted functions**, **12 linked (three global / nine static)**;
  **13 copies / duplication 1.083**, **4,215 source JIT bytes**. All twelve
  linked members execute in every epoch. No independent admission gain over
  R's thirty providers is claimed.
- **28 confirmed distinct functions executing initially**, phases **28 / 28 /
  27 / 29** (initial, replacement, stale refusal, rollback). These combine
  entry hits with the observed internal helper without counting it twice.
  Compiled entry calls: **802 / 891 / 888 / 890**.
- Equal 32-byte BusyBox output, zero native fallbacks and source-native imports
  each phase. Stateless replacement, ESTALE refusal and rollback pass;
  importer routes reloaded **zero**.

Fresh paired individual loads admit **14/14** selected providers on that same
image; complete linked packages admit **12/14** selected members, with the two
BTF failures above explicit. Initial linked-object verification totals
**54.064 ms**; all linked epoch loads **60.399 ms**. Fourteen separate individual
loads total **261.504 ms**. These are noisy single observations across different
load groupings and entry layouts, not a verification-speedup claim.

The refreshed full plan consumes M3's latest generated manifest: **184
entry-ready / 847 unavailable**, **131** groups across the pinned 1,031 names.
Candidates remain partial/diagnostic, not exclusive ownership. M2's separate
pinned-image census is **892 compiled / 222 actually admitted**, comprising
115 source-bearing and 107 probe-only entries. This step is not a full linked
cohort admission run. Native scope evidence remains **one pair physically
joined / zero admitted**, not rerun; finite sleepable SCC evidence is below.

No fresh call timing in this observer-enabled guest. Retain separate-image
call-plus-helper costs **50–60 ns copied / 960–1,170 ns L1** and measured helper
placement: two copies / 1,243 bytes versus one dynamic copy / 626 bytes.
S's **13.4–14.1 / 141–149 ns** references use another body/path. Updated typed
import timing, native IRQ cycles and the full linked cohort remain unfinished.

The runner now freezes its image before hashing/booting under its build lock,
fixing the observed shared-image replacement risk. Older result inputs had
been archived during shared disk cleanup; only eleven required metadata files
and the prior guest feature vector were recovered. Current image/BTF/address/
KOperation inputs and R providers are copied into one reusable input directory.
Completed builds are reused while direct-only groups avoid the unnecessary
whole-program annotation overhead. No kernel checkout/build change is made.

Raw: `results/lk-refresh-20261005/` (all first failures, annotated candidate
inventory, frozen manifest, plan, fresh individual consoles, package builds,
composed console and summaries). Host census regression and KVM checks pass.

## Cyclic dependency loading and handle replacement (2026-10-05)

The package planner now describes SCC loading through stable L1 entry stubs:
load every object before binding export handles. Host regressions exercise a
two-component cycle and retain symbol, BTF prototype and type-version refusal
on both edges. A separate scalar fixture derives its contracts from actual
object BTF (`s64(u64,u64)`, no object type versions) and uses this same planner.
These fixture contracts are diagnostic, not M3 ownership manifests.

Four-vCPU/3-GiB KVM executes the cycle through the existing sleepable L1 root
kfunc on the existing full-config image
`5920014e53e358b3f7152deb9ce4db2998ae52705a9611934f8cae9fcb99c97d`:
Linux `7.1.8-00292-g38d069e71fc3-dirty #102`, Clang/LLVM 18.1.3. No kernel
checkout or build change is made. Both component objects load before handle
publication. Actual loaded BTF reports **two global / zero static members**,
**two copies / duplication 1.000**; neither program contains its peer's body.
The cyclic dependency graph executes finite A-to-B and B-to-A paths, not
recursive re-entry. This does not establish cyclic BusyBox IRQ routing.

The guest loads **six programs cumulatively**: five component programs
(initial A/B, replacement B, stale unpublished B, rollback B), plus one
ordinary syscall controller. **Two component programs plus the controller**
are active after binding/rollback. Initial component verification totals
**13.950 ms**, controller **4.028 ms**, all six loads **27.686 ms**, single
observations. Ten test calls give **eight successful results / two ENOENT
refusals**. Unbound A and unbound peer B publish no output. Replacing B changes
A's result from 38 to 45; rollback restores 38. B epochs advance 1/2/3 while
A's program ID and epoch stay unchanged. Stale publication returns ESTALE;
**importers reloaded: zero**. Synthetic Linux-source admission gain: **zero**.

Initial failures are retained: a two-argument kfunc declaration mismatched
native BTF; correcting its arity still failed with an incomplete
`bpf_prog_aux` type. Compilation now uses the loading image's full generated
BTF header and the actual reserved third argument, supplied by the stock
verifier. No pointer access or verifier bypass is introduced. The minimal R
image then admitted the objects but ordinary syscall test-run returned
ENOTSUPP. Its `CONFIG_NET=n` selects the inline unsupported test-run stub;
the existing full-config `CONFIG_NET=y` image provides the implementation.
This also explains the older scope fixture's ENOTSUPP; that fixture has not
been rerun and its execution count stays zero.

No new BusyBox or timing run is claimed. Retained main evidence remains
**27 active / 30 cumulative component programs**, 16 observer loads,
**28 admitted sources**, **12 linked (three global / nine static)**,
**27 confirmed executing initially** (phases 27/26/25/26), duplication 1.083.
Retained separate-image call-plus-helper medians are **50–60 ns copied /
960–1,170 ns L1**, versus S's separate **13.4–14.1 / 141–149 ns** references.
Native scope pairs remain **one physically joined / zero admitted**.
Full 1,031-function linked admission, native IRQ cycles and updated typed
import timings remain unfinished.

During this step R's shared image path changed from `4deace95…` (#14) to
`edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`
(#15). The retained BusyBox result uses #14. Refresh native addresses,
KOperation IDs and source packages before measuring the cohort on #15.
The cycle runner freezes its own image under its reusable-build lock and
removes its rootfs/initramfs after execution.

Raw: `results/lk-cycle-20261005/`; latest passing guest and measured summary:
`final/console.log`, `final/summary.json`. Earlier API/BTF/test-run failures
and the first full-config success remain alongside it. Host import tests pass.

## Address transport and twelve linked sources (2026-10-05)

`route.py` and `cohort.py` accept R's `--address-plugin`. The existing LLVM
analysis runs on the lowered component before entry generation; selected
exports pass address-only pointer arguments as original native frame bits,
including null. It does not change source signatures/instructions or grant
memory access. Dereferences, escapes and pointer reconstitution retain typed
accessors. `address-arguments.json` survives a localized policy retry and is
cleared before a new build. This consumes R's generic argument rule, not an
additional compiler recognition rule or verifier change.

On the unchanged R image `4deace95…` (full hash below), stock Linux 7.1.8 #14,
LLVM/Clang 18.1.3, four-vCPU/3-GiB KVM measures three paired sources:

| Source | Cached individual admission / ms | Linked admission / ms | Policy |
| --- | --- | --- | --- |
| `copy_from_kernel_nofault_allowed` | pass / 0.463 | pass / 0.482 | static after global UNKNOWN-reference rejection |
| `shmem_file_open` | pass / 0.607 | pass / 0.612 | static after global UNKNOWN-reference rejection |
| `set_normalized_timespec64` | pass / 0.961 | pass / 1.179 | static after global UNKNOWN-reference rejection |

The address report classifies argument zero of the pointer query only. Both
other reports are empty; their pointer accessors and R's existing staged
field/output contracts remain. These effects are transitional, not evidence
of direct owned-field stores or new write authority. The file/timespec
packages are partial M3 candidates, not ownership proofs. The LLVM 18 MCInst
26 diagnostic is retained; the existing compiler's assembly encoding fallback
produces the final objects with all instructions visible to the verifier.

New paired result: **3/3 individual / 3/3 complete linked-object admissions**,
all **three static**. Admitted-object verification totals **2.273 ms**;
all linked attempts total **3.514 ms**, single observations. Using the latest
result per source across **22 distinct** incremental census probes gives
**10 individual / 8 complete-object source admissions**. This revisits the
previously rejected pointer query; it is not a uniform full-cohort rerun.

The final composed collection loads **nine linked objects plus 16 unchanged
R providers** on that same image:

- **27 active / 30 cumulative component programs**, plus **16 cumulative
  diagnostic fentry observer programs**. One program is saved versus R's
  28-provider layout by making the shared VMA helper internal.
- **28 admitted sources**, **12 linked (3 global / 9 static)**, **13 copies /
  duplication 1.083**, **4,215 source JIT bytes**. Initial selected-object
  verification **40.914 ms**, one observation; no verification-time speedup
  claim from this noisy sample.
- **27 confirmed sources executing initially**, phase counts **27 / 26 / 25 /
  26**; all **12/12 linked sources execute in every phase**. Entry-call totals
  **804 / 844 / 838 / 812**. New linked entries receive **8 / 5 / 6** calls
  respectively in every phase. Source identity combines entry counters and
  observed subprograms without counting the helper twice.
- Zero native fallback/source-import calls and equal 32-byte BusyBox output
  in every phase. Stateless replacement, stale rejection and rollback pass;
  importer routes reloaded **0**. R's admitted-provider gain is consumed;
  no additional LK admission gain over R's 28 is claimed.

The earlier collection in this step with ten linked sources also passes
(`r-composed/`: 26 confirmed initially). The final `r-composed-wide/` is the
retained main result. The full plan remains **144 entry-ready / 887 unavailable
/ 108 groups**; M2's separate census remains **892 compiled / 221 actual
admitted** (115 source-bearing, 106 probe-only). Full linked admission and
cyclic runtime binding are unfinished. The preceding scope result remains
**one native pair physically joined / zero admitted**; it is not rerun.

No fresh timing is taken in these observer-enabled guests. Retain the
separate-image stable-clock **50–60 ns copied / 960–1,170 ns L1**
call-plus-helper medians and measured placement: two helper copies / 1,243
bytes versus one dynamic copy / 626 bytes. Historical S references are
**13.4–14.1 / 141–149 ns**. S's new `02f2b92d` separate instrumented image
reports **66.608 ns mean entry medians**, linked **13.438–14.062 ns**, with
disabled probe conditions and retained TSC warnings. That is not a measured
LK importer cost on this image; remeasurement on the borrowed-scope path is
still required.

Raw: `results/lk-address-20261005/` (paired consoles, policy/analysis output,
both composed guests, incremental aggregate and host regressions). Cohort and
policy host tests pass; no kernel checkout/build change is made. One reusable
build directory is retained; the unused 124-MiB native link intermediate from
LK's older timing variant is deleted, preserving its image and final BTF.

## Section-selected entry in the linked collection (2026-10-05)

The component route selects boot alternatives before machine imports and P
instruction lowering, matching R's section-enabled entry pipeline. Both route
and census accept explicit section/P plugins and the loading guest's measured
CPU feature file. The existing U/P compiler rules lower the selected volatile
register MOV; no kernel source body, verifier semantics or budget changes.

Four-vCPU KVM on the unchanged R image
`4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`,
stock Linux 7.1.8 #14, LLVM/Clang 18.1.3 admits `fault_in_kernel_space`
as **one global source member in one entry program**. Linked verification is
**0.282 ms**, cached section-enabled per-function verification **0.359 ms**,
single observations. This consumes R's admission gain; LK adds no admission
over R. The current plan still has **144 entry-ready / 887 unavailable**
functions in **108** diagnostic/partial-candidate groups.

The pointer-query peer `copy_from_kernel_nofault_allowed` compiles but remains
rejected: global UNKNOWN-reference failure, then caller-context static
verification stops at `R2 pointer arithmetic on scalar_or_null prohibited`.
The cached individual entry rejects at that same pointer arithmetic. New
paired admission is **1/2 individual / 1/2 complete linked-object sources**;
linked verification across attempts totals **1.045 ms**, with **0.282 ms** in
admitted objects. Across the twenty distinct probes measured in these census
steps, totals are **7/20 individual / 5/20 complete-object admissions**.
No failed object's source is dropped to claim a complete component.

The composed guest loads six linked objects beside 18 unchanged R providers:

- **26 active / 29 cumulative component programs**, plus **13 cumulative
  fentry observer programs**. Keeping the VMA helper internal saves one active
  program against R's 27-provider layout.
- **27 admitted source functions**, including **9 linked members: 3 global /
  6 static**. The linked sources contain **10 copies / duplication 1.111**,
  **3,919 source JIT bytes**; the shared VMA helper retains two copies / 1,243
  bytes. Initial selected-object verification is **22.557 ms**, one observation.
- **25 confirmed source functions executing initially** (24 entry providers
  plus the internal helper); phase counts are **25 / 25 / 24 / 26** for initial,
  replacement, stale rejection and rollback. All **9/9 linked members execute
  in every phase**. New scalar entry receives **227 / 228 / 227 / 226** calls.
- **750 / 827 / 819 / 810 compiled entry calls**, zero native fallbacks and
  source-native imports, equal 32-byte BusyBox output each phase. Stateless
  replacement, stale rejection and rollback pass; importer routes reloaded **0**.

Source counters and diagnostic fentry observations are combined by source
identity; the admitted/provider count is not an assertion that every source
executed. These bounded source-execution counts remain distinct from M2's
**892 compiled / 221 actually admitted** per-function census (115 source-bearing,
106 probe-only), and from this report's older cut-coverage column. No full
1,031-function linked admission or ownership result is claimed.

No timing is taken in this observer-enabled guest. Retained separate-image,
stable-clock call-plus-helper medians are **50–60 ns per-entry copy** versus
**960–1,170 ns L1 import**, with helper body/argument setup included. Measured
copy placement remains selected: two helper copies / 1,243 bytes versus one
dynamic copy / 626 bytes. S's **13.4–14.1 ns in-program / 141–149 ns native
boundary** references use a different body/path; these are not pure-call or
same-image comparisons with this composed run.

The concurrent census exposed a reusable-runner race: a waiter made its rootfs
before taking the build lock, then the preceding guest's cleanup deleted it.
Rootfs creation now happens under the lock. A queued real-KVM admission probe
passes after its predecessor's cleanup. The census retains pre-console driver
failures instead of attempting to parse a missing verifier console. Raw first
failure is preserved, not counted as a verifier rejection.

Raw: `results/lk-sections-20261005/` (paired admission, composed console and
summary, queued-runner regression, driver failure and retry). Host cohort,
localized policy retry and scope regressions pass. One native scope candidate
pair remains physically joined / zero admitted from the preceding source
probe; no scope admission or cost measurement is rerun here. Full cohort and
cyclic dependency runtime binding remain unfinished. No kernel build or
checkout change is made.

## Split-scope placement (2026-10-05)

`route.py --scope-pairs FILE` adds an entry's discovered opener/closer as
internal members before native-import lowering. It preserves the requested
entry interface and source bodies. `--join-scopes` records explicit stock
preemption/RCU kfunc effects and gives caller-held members static linkage.
Balanced members retain global linkage; unresolved effects remain unresolved.
`scope-placement.json` counts actual same-program membership separately from
`scope-joins.tsv`'s resolved explicit-effect pairs. Neither analysis is a
verifier or a lock/lifetime proof; native imports may have unmodelled effects.

On the full pinned native IR, `scope_inventory.cpp` finds **32 candidate entry
placements / 4 distinct preemption source-site pairs** among 1,031 roots.
**281** roots have balanced modelled effects (including no explicit effects),
**10** need caller-held effects and **740** are unresolved: cycles or unequal
return effects are not inferred away. Native counter forms are discovery
candidates only; the existing machine compiler still validates their lowering.
IRQ flag-slot identity, native RCU idioms and conditional trylock outcomes are
not covered by this inventory. Only `__legitimize_mnt` among the candidate
entries has a current R real-argument entry.

Automatic expansion of that root joins **one native candidate pair in one
entry program**: `__legitimize_mnt`, `_raw_spin_lock`, `_raw_spin_unlock`.
All **3/3** source members compile, requested policy **1 global / 2 static**.
The automatic and explicit-member objects are byte-identical. Four-vCPU KVM
on R's unchanged `4deace95…` image, Linux 7.1.8 #14 and LLVM/Clang 18.1.3,
admits **0/3** members / **0 native scope pairs**; the sole entry fails
`access beyond struct vfsmount at off 56 size 8`, verification **0.931 ms**.
R's cached per-function root also fails that bounds check (**7.744 ms**, one
observation). No programs from this one-entry object are admitted.

The lowered root's full explicit-effect summary is unresolved, so no resolved
native pair is claimed from that summary. The source lock global `mount_lock`
also remains copied into a BPF map: this object cannot replace Linux's shared
lock until U's native-global binding preserves it in place. The object is
admission-only and is never published or executed. The candidate pair count
is physical compilation placement, not admitted locking behavior.

A separate scalar diagnostic demonstrates the stock-verifier mechanism:
one program, two members, **one global / one static**, **one cross-function
preemption pair admitted**, two body copies / duplication **1.0**, **1.250 ms**
verification. Making the opener global instead fails with `unmatched attempt
to enable preemption`; publishing an unbalanced entry fails with
`BPF_EXIT instruction in main prog cannot be used inside bpf_preempt_disable-ed
region`. Source operations and bodies stay intact; no synthetic balancing,
inlining, verifier change or budget increase is used. Host tests also cover
explicit RCU pairs and refuse to infer balanced unequal exits.

Attempted ordinary syscall test-run of the scalar object returns `ENOTSUPP`
(type 31) on both the R and canonical images. This is retained as a failed
execution diagnostic; the experimental runner mode was removed. No fixture
execution or BusyBox gain is claimed. The initial whole-subset machine-pass
inventory was stopped after several CPU minutes; native candidate inventory
reuses the pinned IR directly, and its unused 122 MiB intermediates are removed.

Raw: `results/lk-scopes-20261004/` (inventory, placement, paired source stock
logs, positive/negative fixtures, failed execution diagnostics, host regression
and `summary.json`). The full linked cohort and cyclic scope handling remain
unfinished. Composed/cost experiments are not rerun this step: retained latest
BusyBox evidence remains **25 active / 28 cumulative programs**, **26 admitted**,
**8 linked (2 global / 6 static)**, **24 confirmed executing** each epoch;
12 observer loads are separate, selected verification 21.244 ms, duplication
1.125. Retained separate-image costs are **50–60 ns copy / 960–1,170 ns L1**
including helper body/setup, versus S's separate **13.4–14.1 / 141–149 ns**
references. No kernel checkout change is made.

## Expanded entry set and eight composed linked sources

The linker now accepts explicit signature/shared-accessor manifests and an ABI
plugin, including R's existing generic wide multiply comparison/shift passes.
The incremental driver forwards these inputs to compilation instead of planning
with newer signatures but compiling with the fixed 129-entry set. With R's
current inputs the full pinned plan has **144 entry-ready / 887 unavailable**
functions in **108 ready groups**. Completed jobs contribute to an incremental
`summary.json`; rejected objects contribute no complete-object admissions.

Four-vCPU KVM on the same `4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`
R image, LLVM/Clang 18.1.3, stock Linux 7.1.8 #14, measures five additional
sources in three diagnostic groups:

| Group | Sources | Individual admissions | Complete linked-object admissions | Result |
| --- | ---: | ---: | ---: | --- |
| Cut `vruntime_eligible` | 1 | 1 | 1 | Wide comparison lowered; global UNKNOWN-reference rejection, static retry passes |
| Partial `super_block` | 2 | 2 | 2 | One global, one static member after localized retry |
| Partial `hrtimer_cpu_base` | 2 | 0 | 0 | `hrtimer_bases_first` is not an allowed kernel function |

All five compile; **3/5** admit individually and in complete linked objects.
Admitted policy is **1 global / 2 static** and admitted-object verification
totals **1.907 ms**; all linked attempts total **4.335 ms**, single observations.
Together with the preceding thirteen distinct probes, the incremental coverage
is **18/1,031 compiled sources tested, 6/18 individually admitted versus 4/18
in complete linked objects**. This is not the full linked census. Failed-object
transient entry-load counts remain unknown. No rejected member is dropped.
An obsolete request for the old standalone `calc_wheel_index` group stopped the
first driver after two completed groups: the expanded call graph merges it into
`cut:__anon_vma_prepare`. The raw failure is retained; the hrtimer continuation
and aggregate report consume the actual retained plan.

The composed collection adds `vruntime_eligible` and the previously admitted
PELT leaf, and uses the fresh two-entry `super_block` object. It loads five
linked objects beside 18 unchanged R providers:

- **25 active / 28 cumulative component programs**, plus **12 cumulative
  diagnostic fentry observers**. One active program is saved versus R's
  26-provider layout by keeping the VMA helper internal.
- **26 admitted source functions**, including **8/8 linked** with **2 global /
  6 static** policy. Selected initial verification is **21.244 ms**, one
  observation. The summary's 6/8 old-cut paired column remains a different
  entry model; all eight have admitted R typed per-function providers.
- **24 confirmed source functions in every phase**, including all eight
  linked members. `vruntime_eligible` receives 20/23/42/29 calls and the PELT
  leaf 14/18/14/22 across initial/replaced/stale-refused/rollback. Provider IDs
  18 and 22 remain at epoch 1 while the first package is replaced/rolled back.
- Zero source native-function imports/fallbacks, equal 32-byte BusyBox output,
  stale refusal and stateless rollback with `importer_routes_reloaded=0`.
- **9/8 body copies**, duplication **1.125**, **3,851 source JIT bytes**.
  The VMA helper's measured choice stays two per-entry copies / 1,243 bytes.

R already admits 26 providers with its wide-arithmetic rule; this integrates
that gain into LK, not a separate LK admission gain. R's entry-only exercised
count omits the internal helper that LK's fentry observer confirms. Call costs
are not rerun: retained separate-image estimates remain **50–60 ns copied /
960–1,170 ns via L1**, including body/setup, next to S's separate **13.4–14.1 /
141–149 ns** references. Full 1,031-function linked admission/composition,
arbitrary cycles and stateful replacement remain unfinished.

Raw: `results/lk-cohort-144-20261004/` (plan, incremental summary, paired stock
logs and `r-composed/`). All paired/composed image hashes match. Host tests cover
incremental rejection/admission accounting, member retry and typed bindings;
Python/shell checks pass. The KVM runner builds with warnings as errors. No
Linux body, verifier semantics/budget or kernel checkout is changed.

## Incremental cohort census and sixth composed source

`cohort.py` inventories all **1,031** pinned source names. The current typed
entry generator supports **129**; **902** remain explicitly entry-unavailable,
across **98** entry-ready groups. Unique M3 candidate assignments use their
candidate ID; ambiguous/unassigned functions use the induced cut call graph.
Partial candidates are diagnostics, not exclusive ownership claims. The plan's
supporting cut columns retain the older 855/140 census, not a new full-cohort
measurement or R's typed-entry admission baseline.

The linker now namespaces both the inserted call/declaration and definition
of each generated staged-field helper. Previously the call retained the shared
`ebpfos_function_field_writeback` name, leaving an unresolved extern. This is a
generic correction to R's existing source-effect stage, not a new kernel-body
rewrite. `--kop-ids` also accepts the actual loading image's KOperation IDs.

Paired four-vCPU KVM probes use LLVM/Clang **18.1.3** and R's generated-route
Linux **7.1.8 #14**, image SHA
`4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`.
This differs from the canonical image and the earlier R/timing images.
All thirteen selected source members compile to BPF:

| Group | Sources | Individually admitted | Complete linked-object admissions | Remaining rejection |
| --- | ---: | ---: | ---: | --- |
| Partial `linux_binprm` | 2 | 1 | 0 | `strnlen_user` is not an allowed kernel function |
| Partial `inode` | 3 | 1 | 0 | `R1 invalid mem access 'rcu_ptr_or_null_'` after two localized static retries |
| Partial `task_struct` | 7 | 0 | 0 | Missing extern BTF for `__sched_fork` |
| Cut leaf `__accumulate_pelt_segments` | 1 | 1 | 1 | None; one global member, 18.146 ms verification |

The paired result is **3/13 individually admitted versus 1/13 in complete
linked objects**. No members are dropped from rejected objects. Failed object
loads may transiently load earlier entries before rollback; their transient
program count is unknown. Only complete admitted-object counts are reported.
These admission probes execute no source workload and take no call-cost samples.

Cached R baseline objects omit entry BTF metadata: stock loading succeeds for
some, then LK's member inspection refuses them. The new diagnostic `load-only`
mode records that stock admission separately as `LK_OBJECT_ADMITTED`, closes
the object, and never seals, publishes or executes it. Live component paths
retain their member BTF checks. The incremental census retains completed jobs
and one libbpf archive; the compiler reuses its existing build directory.

A separate partial package adds `bprm_stack_limits` to the preceding five
linked sources. Its global form fails with unknown reference-size/invalid
caller arguments; the localized static retry admits unchanged source under
R's existing single-field staged-writeback contract. Four-vCPU composed KVM
on the image above records:

- **24 active / 27 cumulative component programs**, plus **10 cumulative
  diagnostic fentry observers**; three linked objects beside 19 cached providers.
- **25 admitted source functions**, including **6/6 linked members** with
  **1 global / 5 static** policy. Selected initial verification is **4.317 ms**,
  one observation. The summary's older-cut paired column (4/6) is a different
  entry model; all six have admitted R typed per-function providers.
- **23 initially confirmed composed sources**, then **23/23/22/24** across
  initial/replaced/stale-refused/rollback. All six linked members execute every
  phase; `bprm_stack_limits` executes four times per phase. No count gain is claimed.
- Zero source native-function imports/fallbacks, equal 32-byte BusyBox output,
  stale epoch refusal and stateless replacement/rollback without route reinstall.
- **7/6 source body copies**, duplication **1.167**, **2,352 source JIT bytes**.
  The shared helper still has two copies totaling 1,243 bytes.

Call costs were not rerun on this image. Retained same-image placement evidence
on the separate `kvm-clock` image is **50–60 ns per-entry copy versus
960–1,170 ns through L1**, including helper body/setup, selecting two copies
over one dynamic copy. S's **13.4–14.1 ns in-program / 141–149 ns native-boundary**
references are separate body/path measurements. Full matching-image 1,031
linked admission/composed measurement and arbitrary cyclic execution remain open.

Raw: `results/lk-cohort-20261004/native-inventory.tsv` and
`results/lk-cohort-fixed-20261004/` (plan, thirteen paired probes, raw failures,
`r-composed-static/`, host regression). Earlier unfixed/helper-count diagnostic
runs remain recorded separately. LLVM regression verifies two staged helpers
resolve independently; census accounting, Python/shell checks and warning-clean
C collection build pass. No kernel checkout or verifier change is made.

## Entries separated from internal members

`route.py --derive-exports` now uses a full native-IR census of linkage,
address-taking and inside/outside callers. `--exports FILE` accepts the component
plan's explicit entries. The VMA helper is local and called only by its two
selected callers, so it stays an internal member. The VMA object has **two
entry programs and three source members**. `members.tsv` carries all member
policies; `entries.tsv` carries published entries. The loader measures every
member's kernel BTF/JIT copies and admission, including internal members.
Legacy exclusion uses all selected members, avoiding a second helper provider.
Global-rejection retries also consume internal member policies.

Four-vCPU KVM on R's original generated-route image, SHA
`7721ca26035a9993ff6684103c07ca28356210ecf96ddbe8ed32fe138dca463d`,
loads the uninstrumented linked objects beside 20 unchanged R providers:

- **24 active / 30 cumulative component programs**, versus 25 active before
  entry separation; 18 cumulative diagnostic fentry observers are separate.
- **25 admitted source functions**: 5/5 selected linked members plus 20 cached
  providers, freshly admitted in this guest. Selected policy stays 1 global /
  4 static, and selected initial verification is **9.277 ms** (one observation).
- **23 confirmed source functions initially**, including all five linked
  members. Across initial/replaced/stale-refused/rollback phases the totals
  are 23/23/22/24, reflecting incidental activity; no composed-count gain is
  claimed. The helper has four left-entry calls and one right-entry call in
  every phase. All five selected members execute every phase.
- Zero source native imports/fallbacks, identical 32-byte output, successful
  stale refusal and stateless rollback without reinstalling entry routes.
- The helper has **two JIT copies / 1,243 bytes**; all selected source copies
  are **6/5**, duplication **1.2**, with 2,229 source JIT bytes.

The same corrected copy placement also runs on the recorded `kvm-clock` image
from the timing section: **4 active / 10 cumulative programs**, 5/5 admitted
and composed sources, zero observers, 4,000 untraced samples over 800 commands.
Corrected medians are **60 ns left / 50 ns right**, versus **1,170 / 960 ns**
for the preceding same-image L1 dynamic run. Two copies versus one cost
1,243 versus 626 source JIT bytes. `placement.py` still selects copying for
this measured helper. One negative sample and all outliers are retained.
These are instrumented call-plus-body estimates, with timer perturbation;
S's 13.4–14.1 / 141–149 ns references remain a different image/body/path.
Selected initial verification in this timing run is 122.892 ms (single, noisy
observation), not a repeatable verifier-time speedup or slowdown claim.

Source-interface BTF/types and M3 interface versions match each actual loading
image, including internal members. Host entry-discovery tests retain callbacks
and outside-called local functions while omitting the internal shared member;
link/import/retry/report tests and warning-clean C builds pass. No Linux body,
stock verifier, verifier budget or kernel checkout is changed.
The updated loader also passes a fresh L1 dynamic regression: five active /
eight cumulative programs, 5/5 admitted and composed sources, zero observers,
zero fallback/imports and equal output. The helper provider changes 3→11→15
at epochs 1→2→3 while the caller program IDs remain 5/6 at epoch 1. This
regression retains the earlier objects and covers the entry/member metadata
change; no new call-cost estimate is taken.

Raw: `results/lk-entries-20261004/{copy-kvm-clock,r-composed,dynamic-regression}/`,
object builds, `entry-census.tsv`, host checks and `placement.json`.
The first regression attempt found the old export directory had been compressed
for disk cleanup; it stopped before KVM. The retry extracts only its object and
two metadata tables into the owned cache; that diagnostic is retained. The five selected members
also admit in R's typed per-function baseline; U's older cut 3/5 remains a
different entry model. Full matching-image 1,031-function linked admission and
composed counts, arbitrary cyclic graphs and stateful upgrade remain unfinished.

## Measured source-call placement

Four-vCPU KVM compares the existing source calls to `is_mergeable_anon_vma`
inside `can_vma_merge_left/right`, with actual BusyBox VMA arguments. Generic
LLVM instrumentation brackets each original call and records a consecutive
clock-pair control in private per-CPU maps. It does not replay the helper or
change its body. Corrected samples retain negatives and outliers. These costs
include the helper body and argument/register setup; timer perturbation remains.
They are not pure call-instruction costs or a same-body comparison with S.

| Measured placement | Per-entry copy | L1 shared entry |
| --- | ---: | ---: |
| Active / cumulative component programs | 5 / 11 | 5 / 8 |
| Observer programs | 0 | 0 |
| Selected source admissions, global / static | 5/5, 1 / 4 | 5/5, 1 / 4 |
| Shared member copies / source JIT bytes | 3 / 1,869 | 1 / 626 |
| All selected copies / duplication factor | 7 / 1.4 | 5 / 1.0 |
| Corrected median, left caller | 50 ns | 1,170 ns |
| Corrected median, right caller | 50 ns | 960 ns |
| Initial stock verification, single observation | 16.948 ms | 4.010 ms |
| Confirmed composed source functions, every phase | 5/5 | 5/5 |

`placement.py` chooses **per-entry copying for this measured member**: its
median is faster in both callers, at a cost of 1,243 additional source JIT bytes.
The copy run still includes an unused diagnostic helper export entry; separating
entries from internal members is the next linker correction. No placement is
inferred for unmeasured members.

Each placement executes 800 untraced copies of R's exact BusyBox command over
initial/replaced/stale-refused/rollback phases: 4,000 samples, pinned guest CPU 1,
no truncation, zero fallbacks/native imports, identical 32-byte output. Primary
source-execution counters remain separate from repeated timing commands.
`LK_TIMED_MEMBER` also confirms internal helper execution without observers.

Both final runs record `kvm-clock` before and after every phase. The owned build
was reused with standard `CONFIG_HYPERVISOR_GUEST/PARAVIRT/KVM_GUEST` enabled;
its SHA is `32968e7f0b9c192101387a5e5d25786eac042498750fc1d5d1d1a745c310db3b`.
Clang/LLVM 18.1.3 and the unchanged stock verifier compile/admit these five
selected source functions. Earlier non-PV runs had unstable clock-pair costs;
the diagnostic recorded `tsc`, and the PV guest reports inter-CPU TSC skew.
Those raw samples remain diagnostics. This feature-config image is not the
canonical matching image; the other 20 cached R providers were excluded from
these timing runs. The earlier 25-provider run below still confirms 23 source
functions; neither result completes the pinned 1,031-function linked census.

Raw: `results/lk-call-cost-20261004/{copy-kvm-clock,dynamic-kvm-clock}/`,
`placement.json`, kernel configs/build log, earlier noisy runs and host checks.
S's requested 13.4–14.1 ns in-program and 141–149 ns native references use a
different image/body/path. Source-body preservation, private collector maps,
missing/duplicate samples and image/clock mismatch refusals pass host tests.

## Typed L1 import with one shared member copy

`import-bridges.py` generates a kfunc for a selected export from native BTF and
delegates to its existing generated function-route stub. This is the native
caller's handle-bound, epoch-leased path; no program/epoch is cached in the
importer. Only generated L1 glue changes in the owned image snapshot. No Linux
function body or verifier changes. Untagged borrowed object pointers and scalar
results are supported; pointer results and tagged pointers are refused because
this bridge generator has no lifetime contract for them. This pinned kernel
requires trusted object arguments by default; no relaxed argument annotation
is emitted. The stock verifier confirms the callers' trusted VMA pointers.

`link --component-imports` changes outside callee symbols into typed `.ksyms`
imports before U/I native lowering. It preserves source BTF signatures and
removes inherited purity assumptions across replaceable dispatch.
`package-plan.py` checks symbol, prototype, M3 interface versions and shared
read/write versions, then orders dependencies. Before KVM it also compares the
actual importer/exporter ELF function types and loading-image BTF. Typedefs are
transparent for ABI; boolean encoding remains distinct from an unsigned byte.
Full layout versions come from source/M3 and are compared with the image:
ELF forward declarations/flavored helper types cannot supply native layout hashes.
Prototype/version mismatch tests and the actual-BTF check pass.

Both placements below run on the **same** four-vCPU image, SHA-256
`03d2522e2dce2f6de95ea026a3bc0996ff8e48f45eee9975a2eb1482214c4923`.
It is the owned R `f696333e3` snapshot plus generated L1 import glue, built with
Clang/LLVM 18.1.3; it is not byte-identical to the canonical image. The cohort
names/IR and native interface layouts remain pinned. Native Linux bodies are
unchanged. One owned build directory is reused; its source inputs are
hardlinked, with the generated TU unlinked before writing.

| Same-image result | Per-entry copy | L1 shared export |
| --- | ---: | ---: |
| Active component programs | 25 | 25 |
| Linked objects / selected source admissions | 2 / 5 of 5 | 3 / 5 of 5 |
| Global / static selected members | 1 / 4 | 1 / 4 |
| Shared member JIT copies / bytes | 3 / 1,869 | 1 / 626 |
| All selected source copies / duplication | 7 / 1.4 | 5 / 1.0 |
| All selected source JIT bytes | 2,855 | 1,612 |
| Initial verification, five entries, single observation | 4.214 ms | 2.804 ms |
| Cumulative component / observer programs loaded | 31 / 13 | 28 / 8 |
| Initial confirmed BusyBox source functions | 23 | 23 |
| Source call cost / cross-component L1 cost | Unmeasured | Unmeasured |

The dynamic helper receives **five calls in every phase**. It follows
epochs 1→2→3 and provider IDs 3→57→63; stale publication returns `ESTALE`.
Its left/right importers keep program IDs **6/7** and epoch **1**, with
30/18 entry calls per phase. All five linked functions execute in every phase;
the final dynamic run confirms **23 source functions in all four phases**,
zero fallbacks/native imports and byte-identical 32-byte BusyBox output.
Replacements use the same source bytes, new programs and grants. This tests
stateless rebinding/rollback, not state migration or arbitrary dynamic graphs.
Generated native entry stubs exist before publication; cyclic SCC execution
and atomic cyclic-group exposure remain unmeasured.

The five selected functions also admit with R's per-function typed entries;
the older U paired cut admits 3/5. This is a duplication/replacement result,
not a new admission or composed-count gain. Call-cost-based placement is still
pending. S's 13.4–14.1 ns in-program / 141–149 ns native reference is a different
image/path. No full 1,031-function linked admission or execution count is claimed.
Raw: `results/lk-l1-imports-20261004/{composed-copy,composed-final}/`, including
console, summary, object hashes and typed bindings. Host refusal tests and
kernel build failures/retries are retained in the same run directory.

## Two linked objects with a measured shared source member

The earlier four-vCPU run loads the two-export package together with
`can_vma_merge_left`, `can_vma_merge_right`, and their shared callee
`is_mergeable_anon_vma`. The latter three form an explicit call-graph diagnostic
group; M3 leaves them unassigned. They do not establish exclusive component
ownership. All five source members execute from **two linked objects** beside
20 unchanged R per-function providers.

`retry-policy.py` consumes an actual global rejection and changes only that
member's linkage/BTF linkage to static. It reuses the lowered module, preserves
source instructions/signatures, and requires a subsequent stock KVM admission.
It refuses failures outside selected global members. The VMA retries record
three distinct global argument rejections: left caller, shared callee, right
caller. Their static forms pass. Overall policy: **1 global / 4 static**.

Stock fentry observers attach to each source-member JIT copy, read no arguments
and update private diagnostic maps. They confirm **four shared-callee calls in
the left entry and one in the right**, while its own export entry has zero calls.
The observer programs are counted separately and their verifier logs are raw
evidence. This fixes an observed entry-only measurement blind spot. The earlier
per-function R providers also copied this callee into their callers; discovering
its execution is a counting correction, not a new compiler admission or
execution gain over that baseline.

| Earlier collection measurement | Result |
| --- | --- |
| Initially published component programs | 25: 5 linked entries + 20 per-function providers |
| Cumulative successful component loads during epochs | 31, including 2 stale unpublished programs |
| Cumulative observer loads / component-plus-observer loads | 13 / 44 (excluding libbpf capability probes) |
| Linked source admissions | 5/5; R's real-argument per-function providers also admit these 5 |
| Older paired cut admissions for these members | 3/5; it lacks R's typed-entry recovery |
| Source copies / overall duplication factor | 7 / 1.4 |
| Shared source member duplication | 3: left entry, right entry, its own export entry |
| Shared member JIT bytes | 626 + 617 + 626 = 1,869; total source-member bytes 2,855 |
| Initial linked verification, entry order | 711 / 709 / 4,267 / 3,353 / 842 us |
| Initial package load wall times | 57,685,931 / 15,965,411 ns (separate from verification) |
| Initial BusyBox | 25 substituted, 22 entry routes exercised, 23 confirmed source functions; 866 entry calls |
| Replacement / stale-refused / rollback confirmed source functions | 23 / 22 / 24; five linked members in every phase |
| Fallbacks / counted native imports | 0 / 0 in every phase; all outputs equal native, 32 bytes |
| Source copy-call / L1 dynamic-call costs | Not measured; dynamic placement is pending |

The package loader now supports a list of independent objects/entry tables.
It replaces the first package through epochs 1→2→3 while the second package and
20 legacy providers retain their program IDs and epoch 1. Stale publication
fails with `ESTALE`. Replacements use identical source bytes, fresh programs
and grants; no state migration or cross-component BPF call is demonstrated.
The first collection attempt failed during provider checks. Inspection found
that its packager retained legacy exports from the first package; it now
excludes the combined export set. The corrected run passes; the failed run
remains under `linked-five-composed/`.

Raw: `results/lk-shared-cohort-20261004/linked-five-final/console.log` and
`summary.json`; standalone three-member epoch run: `vma-static-composed/`;
global rejection/retry chain: `vma-global-kvm/`, `vma-left-static-kvm/`,
`vma-left-helper-static-kvm/`; final object/layout: `vma-static/`.
Same Clang/LLVM 18.1.3 and R generated-route image as the earlier package below.
This is **five selected members of the pinned 1,031-function cohort**, not a
full linked census or a new matching-image aggregate. Copy placement is the
verified choice for this group; a measured copy-versus-L1-placement decision
still needs the dynamic caller path. Observer-enabled execution is not a call
cost measurement. S's 13.4–14.1 ns / 141–149 ns remain different-path references.
Arena compat isolation is not verification.

## Earlier L1 linked BusyBox package

`inode_just_drop` and `tracefs_d_revalidate`, both in the pinned 1,031-function
cohort, compile together into one object with two RAW_TRACEPOINT entry programs.
The member bodies are extracted together from canonical Linux IR; generated
entries and typed accessors reuse R's compiler rules. These are **2 of 91 members**
of M3's `struct:super_block` candidate, whose ownership is
`shared_or_unresolved`. This partial package is an execution diagnostic, not
exclusive state ownership or a complete component.

Independent verification admits `inode_just_drop`. The visible-global
`tracefs_d_revalidate` fails with `access beyond the end of member d_flags`
and `Caller passes invalid args into func#2`; its static form preserves the
entry's trusted dentry pointer and passes. The measured policy is **1 global /
1 static member**. Linux IR's hidden ELF visibility initially caused libbpf to
demote nominal globals to static. The linker now emits default visibility,
and the runner checks actual kernel BTF linkage against the selected policy.
The first successful hidden-global run is retained but does not establish
independent member verification.

Four-vCPU KVM publishes both exports in one L1 root bundle. Unchanged native
entry routes observe epoch 1, replacement epoch 2, and rollback epoch 3 with
the expected provider IDs. A stale expected-epoch publication fails with
`ESTALE`; the active epoch 2 remains callable. This uses fresh verified
programs and grants with the **same source bytes** and no maps. It demonstrates
stateless rebinding, not state migration or a behavior-changing upgrade.
The 23 other R providers retain their original program IDs and epoch 1.
No cross-component BPF importer was demonstrated.

Raw: `results/lk-l1-components-20261004/policy-epochs-final/`
(`console.log`, `summary.json`, image/object hashes); compilation:
`policy-manifest-build/` (byte-identical to the tested `superblock-policy/`
object, with selected M3 export/type contracts); global rejection:
`superblock-visible-global-kvm/`.

| Measurement | Result |
| --- | --- |
| Component programs published initially | 25: 2 linked exports + 23 per-function providers |
| Component programs successfully loaded across epoch test | 31, including 2 stale unpublished programs |
| Linked source members admitted | 2/2, versus paired per-function 2/2 |
| Source-member copies / duplication factor | 2 / 1.0; each entry reaches its own member |
| Shared generated output-helper copies | 2, one per entry (not a cohort function) |
| Initial linked verification time | 193 / 337 us; bundle load wall time 7,109,770 ns |
| Initial BusyBox phase | 25 substituted / 21 exercised, 472 compiled calls |
| Replacement / stale-refused / rollback exercised | 23 / 23 / 23; 1,115 / 859 / 854 calls |
| Linked members exercised per phase | 2; 4 inode calls + 18 tracefs calls |
| Fallbacks / counted native imports | 0 / 0 in every phase |
| Output oracle | Native and composed equal, 32 bytes in every phase |
| New intra-component / L1 cross-component costs | Not measured |

The workload's incidental scheduler activity changes the exercised count by
phase. The later 23 is not a claimed gain over R's separate 22-function run.
This run contributes **two functions executing from one linked object**;
the other 23 substituted functions retain per-function objects. No program-count
reduction is claimed for these two leaf exports. Their source duplication
factor is 1; no shared source member is available for a placement comparison.
The earlier shared-member fixture below measured copy versus freplace, not
the approved L1 dynamic path. S's **13.4–14.1 ns** in-program and **141–149 ns**
native-boundary numbers remain reference values, not measurements of this run.

Compiler: Clang/LLVM 18.1.3; source `f696333e3`; P/U/I/ABI passes restored from
U's paired cut archive. Loading image is R's generated-route image, SHA-256
`7721ca26035a9993ff6684103c07ca28356210ecf96ddbe8ed32fe138dca463d`.
It contains generated entry registrations and is **not byte-identical** to
the per-function census image. The paired 1,031-function cut admitted 140;
the selected members' per-function admissions are diagnostics on that image.
This is not a new full-cohort admission census. M2's later 869 compiled / 204
admitted remain separate evidence. Arena compat isolation is not verification.

## Earlier static/freplace diagnostics

## Multi-entry component follow-up

The linker now accepts repeated `--entry`, keeps each generated entry's program
section, and provides `--scalar-entries` for one diagnostic entry per member.
`--layout` records which entries reach each member. `--stub-imports` creates
typed, global placeholders for explicitly selected imports; entries must not
be published until every placeholder is bound. Original export bodies compile
separately, without source rewriting. Host extraction/section/BTF diagnostics
pass (`multi-entry-host-final.log`).

Four-vCPU KVM loads **two programs from one component object** and measures
actual kernel function-info copies. Its shared member is global in both entry
programs: **duplication factor 2**, one copy per reachable entry. The ELF has
one body. The alternative binds one loaded export into two entry programs:
**export-body factor 1 plus two stubs**. Globals are verified once per program,
not once per object.

| Measured fixture choice | Programs | Shared body JIT bytes | Stub JIT bytes | Median ns/call, entries 1 / 2 |
| --- | ---: | ---: | ---: | ---: |
| Per-entry copy | 2 | 112 (2 × 56) | 0 | 3.066 / 2.461 |
| One dynamically bound export | 3 | 56 | 56 (2 × 28) | 3.066 / 3.066 |

`report.py` selects **per-entry copy** for this member using the lower mean of
the per-entry median costs. Body-plus-stub bytes happen to tie; dynamic binding
adds a program and trampolines (not included in those byte counts). This makes
no placement decision for unmeasured kernel members. The fixture run loads
**six programs total**: one scalar diagnostic, two copy entries, two stub entries
and one export. It admits **zero cohort functions** and composes **zero linked
BusyBox functions**. All measured paths return the expected result, and detach
restores the unbound placeholder. This is not live epoch rollback.

Raw: `results/lk-component-linker-20261004/multi-entry-final-timing/`
(`console.log`, `summary.json`, entry layouts, compiler and image identities).
The image is the diagnostic timing image described below, not S's image; these
costs cannot be compared directly with S's **13.4–14.1 ns** linked path or
**141–149 ns** native boundary. Verifier times: scalar diagnostic 2,144 us, copy
entries 7,067 / 2,837 us, stub entries 2,472 / 2,348 us, export 451 us. Export
load wall time is 945,340 ns, separate from pure verification time. Samples use
1,024 calls, 33 samples per entry, first three discarded; outliers reach 31.44
ns/call. The earlier generic-stub run has copy medians 2.480 / 2.764 and dynamic
medians 3.086 / 3.086 (`multi-entry-generic-stubs-timing/`); entry variation and
shared-host scheduling limit the precision of this placement comparison.

The two selected cohort members also compile into one object with **two entries**,
but the pinned verifier still rejects it: **0 programs / 0 of 2 admitted** versus
the paired per-function **2 of 2**. Raw compilation: `multi-entry-cohort/`;
admission: `multi-entry-generic-stubs-pinned/console.log` (390 us for the first
rejection; the fixture's six programs load before the cohort probe). This is an
explicit subset diagnostic, not a complete ownership component or a full
1,031-function linked census. No cohort per-call cost was measured.

The refreshed M3 manifest has 1,235 candidates; the paired 1,031-function join
has **341 unique / 235 ambiguous / 455 unassigned** members and 106 selected
candidates (`current-manifest-plan.json`). R's separate run remains
**25 substituted / 22 exercised**, with no LK composed gain claimed.

L1 also rejects an extended program during admission (`ebpfos_check_program`,
`is_extended`) and requires exclusive map leases. Fresh importer loading alone
cannot implement safe epoch publication of a freplace graph. Sealing before
attaching would bypass that property and is not a solution. The updated design
uses the handle-bound L1 entry for general cross-component calls; package
admission and integration with that path remain unfinished.

## Earlier single-selector diagnostic

The pinned four-vCPU KVM run has three source-derived synthetic fixture members
in one object/program. The shared callee has one body and two member callers.
Its original source-static linkage becomes global BTF linkage. The kernel
accepts the BTF and logs exactly one independent validation for each member,
including the shared callee. Four function-info records include the carrier.
The same run loads two importer carriers and one extension export, and binds
that one admitted extension to both importers. Raw:
`results/lk-component-linker-20261004/pinned-final-census/console.log` (the
fixture succeeds before the separate cohort rejection).

Actual mismatch/graph results:

- Stock freplace accepted an `int` versus `u64` return-width mismatch in the
  initial diagnostic (`pinned-compact/`). The loader now refuses it with
  `-EPROTOTYPE` using the actual object and target BTF. Host contract tests also
  refuse unknown or unequal shared M3 type versions.
- Attaching an extension to another extension fails with
  **`Cannot recursively attach`**, errno 22. This happens before instruction
  verification; load-order changes and initial stubs do not remove the ban.
- `BPF_LINK_UPDATE` on the freplace link fails with errno 22. Detaching both
  links restores both original fixture implementations. This is a detach
  test, **not L1 epoch publication or transactional live rollback**.
- A freplace program has one export entry. Sharing that entry among compatible
  importers does not make every global member in its object an independently
  callable shared export. An export needs its own entry program, with one
  member copy per reachable entry; that duplication is now measured above.

The full 1,031-function static plan against U's paired cut census records
**336 uniquely assigned / 229 ambiguous / 466 unassigned** members and 105
selected M3 candidates. Over all 1,227 candidates, 4,706 imports pass unique
owner/prototype/shared-version matching, 4,963 are refused, and 17,089 have no
component export owner. The dependency-first schedule identifies seven cyclic
SCCs. These are static candidate edges, not loaded programs or measured native
transitions. Raw plan: `results/lk-component-linker-20261004/link-plan.json`.
M3's manifest is ownership evidence, not exclusive ownership proof.

Pinned-cohort admission probe:

| Scope | BPF compiled functions | Admitted functions | Programs loaded | Verification |
| --- | ---: | ---: | ---: | --- |
| U's paired per-function cut census | 855/1,031 | 140/1,031 | Per-function census | Existing U raw batches |
| Two selected `task_struct` members, per-function baseline | 2/2 | 2/2 | 2 | Existing U raw batches |
| Those two members linked as global functions | 2/2 | **0/2** | **0** | Rejected in 140 us |

The linked members are `native_send_call_func_single_ipi` and
`native_smp_send_reschedule`. They form an explicit admission diagnostic
subset, **not the full M3 `task_struct` component**. The latter global receives
an unconstrained scalar CPU argument, and the stock verifier rejects
`invalid access to map value, value_size=8 off=536870904 size=8` /
`R4 max value is outside of the allowed memory range`. Per-function synthetic
entry admission cannot imply independent global-function admission.
No source body was rewritten to avoid this rejection.

LLVM 18's existing U assembler spelling workaround was required once. The
existing BTF line normalizer removed two duplicate source-location records;
executable sections and function BTF remain unchanged. The earlier unnormalized
line-info failure, the system-libbpf unsupported-global-data probe, and the
initial optional-BTF drop are preserved in the raw run. Final census uses U's
syscall global-data libbpf probe and the same L1 component flags as its paired
baseline. Compiler: Clang/LLVM **18.1.3**. P/U/ABI plugins are the paired cut's
`b691a797` snapshots. Pinned image SHA-256:
`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`.
Raw compilation: `task-global/`; final admission: `pinned-final-census/`.

Fixture call timing (four vCPUs, CPU 1, 1,024 dependent xorshift calls per
sample, 33 samples, first three discarded):

| Path | Median ns/call | Evidence/limit |
| --- | ---: | --- |
| Intra-component global call | 2.764 | LK fixture |
| One export bound into first importer | 3.369 | LK stock freplace fixture |
| Same loaded export, second importer | 3.066 | LK stock freplace fixture |
| First importer after both links detached | 2.764 | LK fixture |
| S's current linked call | 13.4–14.1 | Different image and call path |
| S's current native boundary | 141–149 | Different image and call path |

**The LK costs are not a same-image comparison with S.** The pinned minimal
image has `CONFIG_NET=n`; stock syscall `BPF_PROG_TEST_RUN` returns errno 524
there. Timing uses the existing `CONFIG_NET=y` test image, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`, guest
`7.1.8-00269-gb809cfaaf37b-dirty`. Outliers reach 35.94 ns/call. Raw:
`results/lk-component-linker-20261004/timing-final/console.log`. The static
fixture verifier reported 347 us; two importer loads reported 3,050 and
2,619 us; export object load wall time was 199,660 ns (not pure verification
time). All paths returned the expected scalar results. This is fixture
execution, not Linux-function substitution.

**Historical main metric: no linked BusyBox function gain was claimed.** R's previously
reported 25 substituted / 22 exercised remains a separate run. No full
1,031-function linked admission census or linked BusyBox composed run completed.
Arbitrary dynamic freplace graphs, cycle patching and epoch-safe importer
relinking remain unimplemented under the demonstrated stock constraints.
Multi-entry static linking is supported. S/R/M3/U integration requirements are in
[`COORDINATION.md`](COORDINATION.md). Arena compat isolation is not verification.
