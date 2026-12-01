# LK integration contract

**R/U/I/M3/S alias/boundary handoff (2026-10-06):** component resolution
clears native `noalias` result summaries on functions/calls, including
transitive members. Same-BTF pointer-alias replacement previously caused six
wrong results in source mode and six after real U cutting; current passes all
12, with six unchanged native allocator controls (30 paired host comparisons;
current-only 18). Cache bytes and BTF prototypes stay unchanged. The `.text`
provider control also reproduces unsafe static retry after LLVM linking drops
the declaration's metadata. LK now honors incoming component-call contracts;
that import refuses static retry while ordinary `middle` still permits it.
Member/refusal and dependency/SCC controls pass. 9acf/981 M3 before/after plans
are identical: 5,221 accepted image bindings, 5,705 other refusals, 19,189
native candidates and 13 cyclic SCCs. Planning grants no runtime authority.
Four-vCPU 9acf Linux7.1.8#2 rejects global middle/imported pointer returns,
respectively 106/96 us; actual BTF global/static 4/0 and 3/1, including root;
copies4/duplication1.0/pairs0. **Loaded0 / admitted0 / costs unmeasured /
linked BusyBox composed0 / gain0**. R's separate completed e8e round reports
23 clean/26 bound on1,020; no LK gain inferred. Full L1 import emission and
linked publication remain open. Raw `results/lk-import-noalias-20261006.tar.gz`
and `results/lk-import-noalias-boundary-20261006.tar.gz`; completed own scratch
archived/removed. No removed producer or global memory lock/queue/cap added.

**R/U/I/M3/S optimized-BTF handoff (2026-10-05):** C++ return packing
records its generated result pointer against its SSA value. The shared C++
private-parameter correction runs before packing if DAE already ran and in
the late component finalizer afterward. Exact producer types survive;
missing/fragment/conflicting descriptions and public contracts remain
unresolved/unchanged. Executable sections and non-debug LLVM are identical
across old/current; either partial fix leaves the wrong two-argument BTF.
The real full-O2 scope fixture now retains its actual one-pointer helpers.
Regression, intrinsic/record, repeated-object, import-BTF and ABI controls
pass, including 200,000 wide-frame host comparisons. The new test is in the
host aggregate; no full aggregate rerun is claimed. Canonical 09ec/#1 KVM:
**2 loaded / 6 admitted fixtures / global entries 2, static members 4 /
verification 370+311 us**. Old optional BTF is discarded, two programs still
load, inventory then aborts: no measured admission gain. Unchanged #108 KVM:
**2/6 / 48 comparisons / exactly 96 counted native transitions / 840+331 us**.
Duplication **1.0**, scope pairs **2** in both positive runs. **Costs unmeasured /
linked BusyBox composed 0 / gain 0**. General non-sleepable L1 import emission
and full linked publication remain open. Raw
`results/lk-parameter-debug-20261005.tar.gz` retains initial failures; own
completed scratch is removed after archiving. No removed generator called.

**R/U/I/M3/S scope-placement handoff (2026-10-05):** LK's C++ planner and
`scope-inventory --native-addresses` now recover explicit stock preempt/RCU
effects from constant `direct-native` inventories with matching symbol
identity. Old conversion loses both opener effects and reports zero pairs;
current and already-cut replay report two pairs, two global/two static ordinary
members. Runtime candidates and missing/mismatching identities establish no
pair. Selected component declarations/compiled definitions do not inherit a
native scope effect from their name. Reports remain optional; unmatched
component boundaries remain global and stock-rejected. No body/call/counter
rewrite or native permission change. New U BTF context-pair wrappers remain
outside this explicit-effect inventory.
I fault lowering already makes all four fixture members private, so final
old/new counted ELF bytes are identical: **no admission or R running gain**.
Canonical 09ec/#1 KVM admits counted **2 programs / 6 fixtures**, verifier
435+275 us, plus an ordinary 2/6 control; unmatched scope rejects. Existing
#108 KVM compares both objects: **4 loaded / 6 unique fixture functions /
96 comparisons**, exactly **96 counted native transitions per object**, two
joined pairs and duplication 1.0 per object. **Costs unmeasured / linked
BusyBox composed 0 / gain 0**; full linked publication/L1 import emission
remain open. Raw `results/lk-scope-binding-20261005.tar.gz` includes initial
aggregate-return/BTF and counter-reader failures; valid diagnostic keeps LLVM
arguments and uses existing C++ ABI description. R's separate 18/1,062 result
is retained; no newer linked unified count is claimed. The aggregate's scope
regression is extended, not a claim of a full aggregate rerun.


**R/U/I/M3/S native-binding handoff (2026-10-05):** U's C++
`u-bound-imports` table and IPI rules now skip declarations marked
`ebpfos.component.import`. Preserve this classification through both explicit
lowering and automatic optimization callbacks; native-only edges still lower.
Actual mixed cut/dispatch + old U produces six wrong results and six
uncounted native calls per mode. New U passes all 48 comparisons over both
modes, six counted native calls and zero misbindings per mode; 120 total
before/after host comparisons, current-only 72. Real IPI component/native
controls, ABI/address/BTF negatives and unchanged caches/prototypes pass.
Canonical four-vCPU #24: old pending object opens as native kfuncs then fails
missing kernel BTF, rc -22; new pending object correctly refuses at open,
rc -2. **Both 0 loaded / 0 admitted / no execution**. The late ordinary
provider oracle after new U on unchanged #108 passes **24 CPU 0–3 comparisons /
1 program / 4 fixture functions / global 4, static 0 / copies 4 / duplication
1.0 / scope joins 0 / verification 408 us**. **Costs unmeasured / linked
composed 0 / BusyBox gain 0**; R's separate array count stays 18/1,062.
General non-sleepable L1 import emission/full publication remain open. Raw
`results/lk-bound-import-20261005.tar.gz`, including both pending-load failures;
own temporary outputs removed and evidence archived. No deleted producer,
kernel/verifier change, native authority or body rewrite.

**R/U/I/M3/S callback-contract handoff (2026-10-05):** C++ linking accepts
resolved component candidates in a mixed callback inventory. The new call
metadata `ebpfos.component.import.targets` contains `(symbol, contract)` nodes;
it survives `globaldce` removal of unused declarations. I dispatch restores
the pending typed declaration, marks the direct call `ebpfos.component.import`
and leaves its section empty. Legacy bound/export maps cannot change the
checked provider contract; runtime native-address selection, local members
and counted native alternatives remain. Old linker refuses; old I redirects
`b` to local `a` through its legacy map and produces six wrong results.
24 host comparisons, six counted native calls and real pending-ELF open
refusal pass, along with ABI/address/BTF negatives and existing callback,
collection/SCC/provider controls. Cache bytes and emitted prototypes unchanged.
Canonical four-vCPU #24 admits **1 program / 4 fixture functions / global 4,
static 0 / copies 4 / duplication 1.0 / scope joins 0 / verification 218 us**;
syscall test-run fails **-524**, the `CONFIG_NET=n` stock stub. Identical ELF
on unchanged #108 `CONFIG_NET=y` passes **24 CPU 0–3 comparisons / 253 us**.
This late-provider object is an in-program oracle, not L1 binding. **Costs
unmeasured / linked composed 0 / BusyBox gain 0**; R's separate array result
stays **18/1,062**, while U's separate exact dd9 provider-static-copy round
is **17/1,009**. General non-sleepable L1 import emission and full linked
publication remain open. Raw `results/lk-indirect-import-20261005.tar.gz`,
including both canonical failures; own temporary outputs removed and evidence
archived. No deleted producer restored/called; no kernel/verifier changes.

**R/U/I/M3/S nullable-result handoff (2026-10-05):** component linking clears
inferred return non-NULL/alignment/dereferenceable summaries before downstream
optimization. Actual source and U-cut replacements kept eight calls but
folded all NULL checks to zero. Removing only `nonnull` still fails after
real leaf-only Attributor inference of `dereferenceable(8)`. The complete C++
fix passes **56 before/after host comparisons**, native-only controls and
unchanged caches/BTF; current-only replay passes 32. Existing returned/effect,
collection/refusal and SCC controls pass; the test joins the host aggregate.
Latest matching M3/canonical 636e plan: **990 cohort, 324 unique / 243 ambiguous /
423 unassigned, 107 candidates; 5,221 bindings / 5,705 refusals / 19,188 native
candidates / 13 cyclic SCCs**. Image matching accepts all resolved contracts;
step-scope spin-lock/unlock imports stay native candidates, not granted calls.
Canonical four-vCPU #24 stock verifier rejects the pointer-return fixture's
global `middle` (**83 us**); a static member retry exposes global `imported`
(**85 us**). That pending import boundary correctly refuses a static retry.
Planned policies 4/0 and 3/1 global/static, copies 4, duplication 1.0, scope
joins 0. **Programs loaded 0 / admitted 0 / costs unmeasured / linked composed
0 / BusyBox gain 0**. R's newly completed separate array count is **18/1,062**,
21 bound, 2,739 calls and zero fallbacks; verified in its raw
`results/r-unified-array-20261005.tar.gz`, on the preceding array pin. General
non-sleepable L1 import emission/full linked publication remain open; the
existing BPF executor-call ABI is sleepable. Actual frozen `get_fs_type`
layout refusal is retained. Raw `results/lk-import-results-20261005.tar.gz`;
own temporary outputs removed and evidence archived. No deleted producer used.

**R/U/I/M3/S replacement-summary handoff (2026-10-05):** C++ linking clears
inferred `returned` parameters when an import resolves to another component,
including transitive member and call-site summaries. An actual identity-to-
increment provider replacement retained six calls but returned the wrong
comparison result before the fix; all six results now match. U's native cut
already clears this fact; native-only summaries stay unchanged. The finalizer
also reuses producer parameter variables from debug intrinsics/records rather
than generating duplicate formal parameters that crash DWARF code generation.
Full BTF prototypes, source caches and executable semantics stay visible.
30 before/after host comparisons and existing effect/ABI/linkage/collection
controls pass. Unchanged four-vCPU #108 stock KVM loads **1 program / 4 fixture
functions / global 4, static 0 / copies 4 / duplication 1.0 / scope joins 0**,
passes **24 comparisons**, verification **255 us**, load wall **1,175,910 ns**.
The fixture provider is linked after optimization as an in-program oracle,
not an installed L1 binding. **Costs unmeasured / linked composed 0 / BusyBox
gain 0**. R's separate completed dd9 count stays **16/1,009**; current canonical
990 has no composed run. Actual `get_fs_type` layout mismatch still refuses.
General L1 import emission/full linked publication remain open. Raw
`results/lk-import-returned-20261005.tar.gz`; own temporary outputs removed,
results archived. No retired producer was restored or called.

**R/U/M3/I/V/S actual-record handoff (2026-10-05):** C++ object checks now
follow each export/import signature's actual BTF IDs. An unrelated same-tag
record in another C unit no longer makes the interface unknown. Published M3
hashes, manifest/image and shared-type checks remain; no BTF/ELF records or
code bodies change and no record is chosen by matching the expected hash.
Real separate-unit export/import controls reproduce the old refusals and now
pass; a changed referenced layout still refuses with the matching record
retained elsewhere. Existing export/collection checks pass. Complete 6dff
`cut:_raw_read_lock` still refuses **`get_fs_type: changed or missing layout:
file_system_type`**; its object has duplicate layouts and FWD-versus-STRUCT
pointer differences. Planned global/static 2/1, copies 5, duplication 1.67,
scope joins 0; no kernel-group load. Four-vCPU #108 stock KVM rejects the
positive-contract fixture's unguarded global pointer dereference with
**`R1 invalid mem access 'mem_or_null'`**, verification **197 us**.
**Programs loaded 0 / admitted 0 / costs unmeasured / linked composed 0 /
BusyBox gain 0**. R's independent original 6dff count stays 16 clean running
of 994. General L1 import emission/full linked publication remain open.
Raw `results/lk-export-layout-20261005.tar.gz`; temporary own outputs removed
and results archived. Deleted producers absent and unused.

**R/U/P/M3/V/S preemption binding handoff (2026-10-05):** native binding
preserves the original storage section in `ebpfos.native.section`; machine
preemption classification and linker scope inventory now consume that same
C++ fact as GS lowering. This clears the complete 6dff `cut:_raw_read_lock`
group's assembly failure without adding asm forms. The next failure is the
preserved actual export contract refusal **`get_fs_type: unknown interface
type version`**; no kernel-group object/admission/publication is claimed.
Planned global/static 2/1, copies 5, duplication 1.67, scope joins 0. Earlier
P attribution was incorrect: early native binding hid the section convention.
Runtime snapshots carry the new header and retain old-revision compatibility.
Real-asm early/late instruction equality and negative controls pass. Unchanged
four-vCPU #108 stock KVM joins **1 split preemption pair**, loads **1 program /
3 fixture functions / global 1, static 2 / copies 3 / duplication 1.0**, passes
**24 comparisons**, verification **517 us**, load wall **7,129,650 ns**.
**Costs unmeasured / linked composed 0 / BusyBox gain 0**. R's independent
original 6dff count remains 16 clean running of 994. General L1 import emission,
full linked publication and shared-member placement measurement remain open.
Raw `results/lk-preempt-binding-20261005.tar.gz`; completed own outputs archived
and temporary builds removed. Deleted Python producers remain absent and unused.

**R/P/U/M3/S compiled-cut handoff (2026-10-05):** C++
`--derive-cut-components --cut-selection compiled` derives unassigned groups
from emitted-object evidence before independent admission. Default `admitted`
is unchanged; R's explicit `compiler_emitted` excludes compiler-side failures.
No M3 boundary/ownership is changed and no admission is inferred. Exact 6dff
M3/BTF/units/census: 15 admitted singleton groups -> **154 compiled groups /
330 members**, largest 121; per-function **751 compiled / 19 admitted of
994** unchanged. Real native-cut fixture/stock feedback joins three functions;
global reader rejects unbounded access (**139 us**), static retry loads **2
programs / 3 fixture sources / global 2, static 1 / copies 4 / duplication
1.33**, **48 CPU 0–3 comparisons / verification 218 us / scope joins 0**.
Its two syscall entries are a diagnostic subset, not all manifest exports or
Linux publication. Complete real three-member `cut:_raw_read_lock` build
fails `llc` on `_raw_read_unlock` x86 `{@cce}` / `{rsp}` constraints; no ELF
or admission remains. The subsequent section-fact fix above resolves this
codegen failure; its original reproduction is raw
`locking/codegen.log` in `results/lk-compiled-cut-20261005.tar.gz`. Planned
global/static 2/1, copies 5, duplication 1.67, scope joins 0. **Programs loaded
2 / admitted fixture functions 3 / costs unmeasured / linked composed 0 /
BusyBox gain 0**. R's separate 6dff count stays **16 clean running / 19 bound
of 994**. General L1 import emission/full linked publication/shared-placement
measurement remain open. Deleted producers absent; own obsolete snapshots and
completed outputs removed, raw results archived.

**R/U/M3/S available-provider handoff (2026-10-05):** C++
`link --provider-components FILE` separates available export owners from M3's
prospective manifest exports. Empty file preserves outside calls as native
candidates requiring U's counted transition and normal authority; it does not
change membership or authorize a native import. Selected bad/ambiguous
contracts refuse without native fallback. Build/cohort/collection adapters
forward the same file; actual represented imports still require matching
provider objects. Real cut/dispatch controls count 12 native calls over six
host comparisons, and actual ELF/BTF collection closure/order controls pass.
Current dc7d planning: 992 functions, 324 unique / 242 ambiguous / 426 unassigned;
default 5,221 bindings / 5,705 refusals / 13 cyclic SCCs. No available providers:
0 bindings / 30,112 native candidates / 0 component cycles, same membership;
these are prospective counts, not admission or authority gains. Actual cached
6dff `cputime_adjust` component compiles in frozen R typed-export form but
four-vCPU stock KVM rejects `R3 type=scalar expected=fp`, **1,236 us**. Identical
ELF with either provider setting; planned global/static 1/0, duplication 1.0,
scope joins 0. **Programs loaded 0 / admitted functions 0 / costs unmeasured /
linked composed 0 / gain 0.** R's separate completed 6dff count stays **16 clean
running / 19 bound of 994**. General L1 import emission/full linked publication
and shared-member placement measurements remain open. Raw
`results/lk-provider-availability-20261005.tar.gz`; completed own outputs removed.

**R/V/U/I/S caller-context retry handoff (2026-10-05):** the remaining
source-text/ELF-repair retry path is removed. `link --caller-context-retry
MEMBER --input lowered.bc --out retry.bc` changes only one existing global
member's LLVM/BTF linkage. Program roots, typed publication boundaries,
imports and already-static functions refuse. `retry-policy.py` now only
reads verifier logs/layout reports and launches C++ plus normal `llc`.
Source/prototypes/executable sections stay unchanged; stale feedback clears
old object/success artifacts. Real four-vCPU #108 stock feedback drives the
adapter: global array-index member rejects unbounded access in 97 us;
static retry admits **2 programs / 3 fixture functions / global 2, static 1 /
4 copies / duplication 1.33**, **48 CPU 0–3 comparisons**, verification
**166 us**, scope joins **0**. Object exactly matches direct C++ output.
**Costs unmeasured / linked composed 0 / gain 0**; no native publication or
cohort improvement. R's separate c775 result stays **16 clean running /
19 bound of 1,009**. Raw `results/lk-caller-context-cpp-20261005.tar.gz`.
General L1 import emission/full linked publication remain open; no removed
producer restored/called. Own obsolete builds removed and results archived.

**R/M3/U/S cohort planner handoff (2026-10-05):** `cohort.py` no longer
selects membership/groups in Python or invokes the retired route producer;
it only orchestrates `link.cpp`. New `--cohort` accepts a function-set table
with coverage explicitly unmeasured; `--coverage` retains measured census
semantics. Real current 39fd manifest/BTF/trace: **981 functions / 323 unique /
242 ambiguous / 416 unassigned / 107 candidate components**; full-graph
**5,221 binary-image-checked bindings / 5,705 preserved refusals / 13 cyclic
SCC schedules**. These are plans, not registration/runtime success. Real
adapter, contracts, actual cut and compiled-collection host controls pass;
invalid reruns remove stale successes. **Programs loaded 0 / admitted 0 /
costs unmeasured / linked composed 0 / gain 0**; no KVM claimed. R's separate
c775 result remains **16 clean running / 19 bound of 1,009**. Global/static,
scope joins and dynamic cost remain unmeasured in this plan; general L1 import
emission/full linked publication remain open. See LK STATUS and
`results/lk-cohort-cpp-20261005.tar.gz`. Deleted producers remain absent;
existing own build reused and completed results compressed.

Rules: [CONTRIBUTING.md](../../../../CONTRIBUTING.md). LK owns
`tools/componentizer/component_link/` and this experiment directory.

**R/I/P/V unified helper handoff (2026-10-05):** the only link failure in R's
completed c775 report is `cputime_adjust`: P's private MC division helper has
instructions but no ELF FUNC. The frozen R recipe omits LK's late C++ finalizer.
`prepare_unified.py` now snapshots/builds `subprograms.cpp` and its header and
adds `ebpfos-component-subprograms,verify` as the last lowering step, after map
finalization. Only these recipe hunks are staged; R's existing default-mode
edit remains its own. All 15 frozen plugins build, six orchestration controls
pass, and the real division helper control is idempotent. Actual cached-unit
replay exactly reproduces R's baseline ELF; finalization adds local
`p.lift.div64` with unchanged `.text` and `fentry/cputime_adjust` bytes.
Four-vCPU KVM on R's exact c775 instrumented image confirms **old relocation
-4005 -> stock rejection `R3 type=scalar expected=fp` into
`ebpfos_function_entry`**, verification **5,182 us**. No budget/authority/ELF
repair; cached source unchanged. **Programs loaded 0 / admitted functions 0 /
costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0 / scope joins 0**.
R's separate count stays **16 clean running / 19 bound of 1,009**. This clears
one real link barrier, not the pointer or native-permission clusters. General
L1 import emission and linked publication remain open. Raw
`results/lk-unified-subprograms-20261005.tar.gz`; own completed build outputs
removed, existing matching image reused, deleted generators remain absent.

**U/I/R/M3/S shared retained-body handoff (2026-10-05):** identical private
helpers in several cut caches now coalesce into one ELF body without a separate
helper unit/native FUNC. LLVM compares executable bodies after symbol/type
remapping; source ABI/type, non-debug producer metadata and writable-state
checks remain. Stale bodies and different real callback inventories refuse;
explicit authoritative units retain precedence. No cached body rewritten.
Real two-export entry/publication/link host pipeline opens **2 programs /
3 source functions / 4 planned copies / duplication 1.33 / global 3, static 0**.
Four-vCPU stock #108 KVM loads that ordinary source fixture and passes **48
test-run comparisons**, **verification 128 us**, scope joins **0**. This is
source-subprogram execution, not native typed publication. Retained #17 admits
the object but lacks test-run support; the failed invocation is preserved.
Successful full guest: **programs loaded 2 / admitted fixture functions 3 /
costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0**. Across all
three guest attempts libbpf loaded six programs (same three source functions).
R's latest completed c775 result is **747 built / 19 bound / 17 exercised /
16 clean running of 1,009**; its largest admission cluster is 322 native kfunc
permission failures, including locking imports. These component fixtures are
not a paired R improvement. General L1 import emission/full linked publication
remain open. Raw `results/lk-shared-retained-20261005.tar.gz`; 36 shared-body host
comparisons plus ABI/pointee/indirect/import/collection controls pass; current
build reused and completed outputs removed. No deleted producer called/restored.

**U/I/R/M3 retained graph handoff (2026-10-05):** C++ cut derivation now
follows calls through reachable `ebpfos.cut.retain` local bodies, including
typed candidate metadata. A real two-level cut previously invented a native
import of a BTF-less helper and omitted its actual callee's dependency. The
correct group retains the private bodies; an existing M3 callee assignment
stays intact and now supplies the real BTF binding/dependency-first order.
Admitted roots/M3 functions remain boundaries even when retained provider
copies exist, with authoritative units used for selected members. New
`retained_local_functions` is diagnostic cache evidence, separate from census
membership and exports; it grants no ownership/field authority. Source inputs
unchanged; 12 host comparisons and direct/indirect/provider/import/SCC controls
pass. The real two-entry compiler object opens: **4 source functions / 5 planned
copies / duplication 1.25**, but its typed load refuses before verification
because the retained kernel lacks native `bar` FUNC BTF. No attach/ELF repair.
One-entry diagnostic stock-admits in four-vCPU #17 KVM: **1 load / 4 fixture
functions / global 4, static 0 / duplication 1.0 / scope joins 0 / 102 us**.
Earlier admission repeat contributes one further load (cumulative **2**).
No invocation/publication. **Costs unmeasured / linked BusyBox composed 0 /
BusyBox gain 0**. R's separate completed count stays **18/991**; c775 is ongoing.
Raw `results/lk-retained-graph-20261005.tar.gz`; own completed outputs removed,
no deleted producer used. General L1 import emission/full linked publication
remain open.

**U/I/R/M3/S typed member-dispatch handoff (2026-10-05):** LK no longer
refuses genuine callback inventories solely because they name local members.
Member ABIs/address records are checked; runtime pointer and full candidate set
stay intact for I's existing typed dispatch. Static/explicit member bodies stay
alive via cut retention until actual direct edges replace metadata-only edges.
Native branches remain counted; cross-component indirect imports still require
L1 lowering and refuse. Graph `compiled_indirect_candidate` and layout
`reachability=candidate_upper_bound` distinguish pending placement from emitted
bodies; the build summary carries `planned_reachability`. No ownership inferred.
Real C++ producer controls pass 72 host comparisons, including six exactly
counted native callbacks, stale-ABI/address refusals and unchanged caches.
Four-vCPU KVM on existing stock #108: **3 simultaneous program loads / 3 unique
fixture functions / 216 comparisons / duplication 1.0 / scope joins 0 /
verification 720 us**. Preferred globals **3/0**, static controls **1/2** each.
Raw-tracepoint type selection is diagnostic, with context-free entries and no
native publication. Earlier retained #17 admits one but returns ENOTSUPP at
test-run; raw failure retained, cumulative successful loads **4**.
**Costs unmeasured / linked BusyBox composed 0 / BusyBox gain 0**.
R's separate latest is **143/22/18 clean running of 991**; write_ibpb's 808
unavailable-import roots remain U's assembly authority/compiler handoff.
Recorded eight indirect cut units are no longer present, so no paired R
comparison claimed. Raw `results/lk-indirect-members-20261005.tar.gz`; completed
own outputs removed. General L1 import emission/full linked publication remain
open. No removed producer used or kernel/verifier change.

**U/I/R/M3 retained-member and entry handoff (2026-10-05):** `link.cpp` now
retains U's `ebpfos.cut.retain` bodies as local subprograms; the previous cached
assembly dropped one into an unresolved import and libbpf refused it. Explicit
members retain authoritative-unit precedence; competing retained copies refuse
until a helper unit is supplied. Unmarked bodies and genuine indirect-member
inventories keep their current boundary/typed-lowering requirements.
Inventory columns `unit_root` and `component_entry` come from C++. The build
orchestrator prepares unit roots and emits entries only for manifest exports.
Thus a private helper lacking native FUNC BTF builds inside the exporter rather
than requiring a nonexistent independent native entry. Both implicit and
explicit helper forms open in the real C++ entry/publication/link host pipeline:
2 source members, 1 export/program, unchanged cached inputs.
Four-vCPU #17 KVM admits the linked object plus an explicit-member control:
**2 loads / 2 unique fixture members / global 2, static 0 / duplication 1.0 /
scope joins 0 / verification 112 us**. Execution/publication and costs remain
unmeasured; **linked BusyBox composed 0 / BusyBox admission gain 0**. Raw,
including the initial no-entry-section harness failure, is archived at
`results/lk-retained-members-20261005.tar.gz`; completed own builds removed.
No deleted producer restored/called. General L1 imports/full linked publication
remain open; R's separate a306 clean running count remains 14/1,020.

**R/U/M3 compiled import handoff (2026-10-05):** `link.cpp` now uses extern
FUNC BTF linkage for represented source imports. Defined global/static member
copies are local subprograms, so a caller-only object no longer incorrectly
requires another component exporting the same symbol. Absent refused manifest
imports stay full-manifest diagnostics without blocking the compiled subset.
Represented refused imports fail both collection and standalone object checks;
the old standalone checker returned success for that actual invalid binding.
Actual stale width/layout, missing dependencies, export and cyclic schedule
controls pass. Native counted-U requirements and future emitted L1 binding
records remain separate. No runtime installation or KVM execution claimed.
Raw `results/lk-extern-imports-20261005.tar.gz`; completed own outputs removed.
**New loads/admissions 0/0 / costs unmeasured / linked BusyBox composed 0**.
R a306 remains 14/1,020 clean running; latest canonical 1,013-root / 983 has
no matching-source composed measurement. General L1 import emission and linked
publication remain open; no deleted generator restored/called.

**R/P/U/M3 scope-placement handoff (2026-10-05):** the LLVM resolver now
retains alternative scope sites across equal-depth branches. Previously a
conditional opener stayed global, zero joins were reported, and its linked
caller failed stock verification at the close. Four-vCPU KVM on retained #17
now admits **2 programs / 4 fixture members**, **2 global / 2 static**, duplication
**1.0**; old linked/Clang controls and the unmatched entry still reject. Stock
verification **355 us**, load wall time **3.882 ms**. **4 site-pair candidates /
2 function pairs** are joined. Alternative-site combinations can overapproximate
correlated paths; these are placement reports, not executed-pair counts or proofs.
Unequal depths, loops, recursion and native-import effects remain unresolved;
keep the stock verifier as oracle. Host typed boundaries remain global and
cached input bodies are unchanged. No kernel or removed producer used.
Raw `results/lk-scope-branches-20261005.tar.gz`; completed own outputs removed.
**Costs unmeasured / linked BusyBox composed 0 / BusyBox admission gain 0**;
R's separate a306 clean running count remains 14/1,020. General L1 import emission
and matching-cohort linked publication/execution remain open.

**R/U/M3/V cached member-type handoff (2026-10-05):** C++ unit assembly now
compares retained source pointee layouts before ordinary LLVM type remapping.
Opaque pointer ABIs alone accepted a stale callee's same-size field reorder:
the linked host returned 100 instead of the source result 7. Recursive records
and array dimensions reproduce the defect and now refuse. Matching types and
typedef aliases pass 24 linked host comparisons; actual U/R, pointer-storage
and wide/byval entry controls pass. Keep source debug contracts on cut units;
missing/forward records are incomplete evidence, not proof of a layout match.
No bodies, global/static policy, BTF contracts or verifier rules changed.
Raw `results/lk-unit-pointees-20261005.tar.gz`. **New loads/admissions 0/0 /
costs unmeasured / linked BusyBox composed 0**. R's newest a306 observation is
758/17/14 clean running of 1,020; current 991-root / 260 matching-source running
is still unmeasured. General L1 import emission remains open. Completed own
host outputs are removed and archived; no deleted producer restored/called.

**R/U/M3 compiled dependency handoff (2026-10-05):** collection scheduling
now uses each ELF's checked `export_check.component_import_symbols`, not all
imports in the full component manifest. The old planner falsely required an
unused third component and classified a manifest-only reverse edge as a
cycle. Both are corrected; an actual two-way ELF import still produces a
`stubs_first` SCC, and a missing actual dependency still refuses. Top-level
`dependency_order` retains the full manifest graph; use
`linked_collection.dependency_order` for these compiled objects. Future L1
thunks require emitted binding records. No runtime binding/stub installation
or epoch execution is claimed. Raw
`results/lk-represented-imports-20261005.tar.gz`. **New loads/admissions 0/0 /
costs unmeasured / linked BusyBox composed 0**; R's recorded 11/993 and the
current 1,004-root matching-source pipeline remain separate. Completed LK
host outputs were removed before the build; deleted producers stay absent.

**R/U/M3 actual import-BTF handoff (2026-10-05):** `link.cpp` now checks a
compiled caller's represented cross-component source imports against the
resolved BTF prototype and interface layout versions. The previous plan
accepted caller `foo(int)` with manifest/exporter `foo(long)` because its
exported entry ABI was unchanged. That actual ELF is now refused, as is a
16->24-byte imported-pointee layout change behind a scalar entry. Matching
contracts count **1 actual import in the caller / 0 in the exporter**; normal
dependency/SCC and native-counting requirements are unchanged. Source imports
absent from the compiled subset are not counted. Future lowered L1 thunks need
their own emitted binding records; no runtime binding is established here.
Raw `results/lk-actual-imports-20261005.tar.gz` retains the pre-fix acceptance
and corrected binary controls. **New loads/admissions 0/0 / costs unmeasured /
linked BusyBox composed 0**; no canonical running gain claimed.

LK deleted 23 inactive build directories before rebuilding (**824->96 MiB**,
99 MiB after rebuild). The old kernel build is gone; its cited runtime image
and BTF are retained in `.build/lk-component-linker/runtime-typed-export/`.
Completed raw results are archived. No deleted generator restored/called.

**S/R/I/M3 typed publication handoff (2026-10-05):** the observed namespaced
export failure is fixed by C++ `DISubprogram` annotations emitting the BTF
declaration tag `ebpfos.component.typed_entry` on global typed helpers only.
L1 kernel **26081f95a** selects a marked candidate from the program's actual
loaded FUNC records, then applies the existing stock-global/JIT/native-BTF
checks. Ambiguous, parameter, static and root markers and unequal prototypes
are refused at publication. The legacy `ebpfos_function_entry` name still
works; namespaced cached objects without markers must be regenerated through
C++, and the binary checker now refuses them. Pointer/checked-context entries
keep their existing root path and receive no typed-helper marker.

The actual namespaced P provider now runs 10,000 comparisons twice in #17
four-vCPU KVM; legacy publication runs another 10,000. Original caller PC,
completed steps, zero fallbacks, one lease/logical call and no active calls
pass. Five stock-admitted negative programs each refuse publication with
EPROTOTYPE. **8 successful program loads / 1 unique fixture source admission**,
verification **18,091 us** including controls. Source policy global/static/
folded **0/0/1**, duplication **1.0**, scope joins **0**. **Costs unmeasured /
fixture composed 1 / linked BusyBox composed 0**. The C++ planner still owns
imports, members and dependency/SCC order. Raw
`results/lk-typed-export-20261005.tar.gz`; no deleted generator used.
Current M2 997-root / 4bce end-to-end remains unmeasured; R's recorded 5ed
11/993 clean running result is separate. General L1 import emission remains
open. The diagnostic image was built before concurrent null-argument API
work; those working-tree changes were left to their workstream and are not part
of LK's kernel commit or this execution claim.

**P/S/R entry-only handoff (2026-10-05):** LK's C++ layout census now counts
source-caller and resumable members folded into reachable typed helpers as
`inlined_entry`, with one copy per reachable program. The resumable two-source
host control changes duplication 0.5 -> **1.0**, with global/folded 1/1 and
224 comparisons. Native byval controls remain intact. Actual P producer
assembly bitcode is byte-identical; contracts and caller/nonexport refusals
are unchanged. Raw `results/lk-entry-only-20261005.tar.gz`.

The retained P #15 image stock-verifies both actual linked forms (**2 loads /
1 unique fixture source**, verification **6,019 us**). Whole-module linking
retains `ebpfos_function_entry` and runs 10,000 comparisons on four CPUs with
zero fallbacks, original caller PC, complete steps and one logical-call lease.
Per-unit assembly names the typed helper `ebpfos_entry_3caa91cff62e`; it
passes object/image BTF contracts but **fails native execution**. L1's
`ebpfos_component_typed_export` currently selects only the literal producer
name and falls through to a context root, whose result is zero here. This is
an observed publication bug, not a verifier rejection. S/R need generic,
unambiguous checked typed-export selection; do not compose the namespaced
object on this image. No kernel or native source was changed by LK.

Source policy **0 global / 0 static / 1 folded**, duplication **1.0**, scope
joins **0**; kernel FUNC records are the global root/helper, not the folded
source. **Costs unmeasured / fixture composed 1 (whole-module only) / linked
BusyBox composed 0**. Current 1,020-root end-to-end remains unmeasured; R/I
c58 recorded composed remains 10/1,016. No deleted generator restored/called.

**R/M2 unified census handoff (2026-10-05):** C++ consumes `compiler_emitted`
when present. This corrects R's recorded c58 compiler count **787 -> 743**;
44 compiler-side `link` failures had been counted as emitted objects. Actual
ELF relocation failures with `compiler_emitted=1` remain counted. Empty fields
for pending builds stay unmeasured. Legacy tables still use stage inference;
contract bindings, membership, admission facts and SCC order are unchanged.
Recorded-table controls match R **743/10**, I c58 **766/10**, and current
1,020-root compatibility projection **146/13 raw**, with 12 pending builds.
The last includes the already reported invalid stale INVLPG descriptor case;
it is not valid source execution or a gain. Raw
`results/lk-cpp-unified-tsv-20261005/`. **New loads/admissions 0/0 / costs
unmeasured / linked BusyBox composed 0**; R/I c58 recorded composed remains
10/1,016 and current canonical running remains unmeasured. No deleted producer
restored/called. General L1 import emission/full linked publication remain open.

**I/R/M3 private pointer-storage handoff (2026-10-05):** the C++ publisher
marks its result map and BTF type-ID declaration `ebpfos.entry.private` with
the source symbol. LK namespaces only that marked entry-private storage
before merging units. Two pointer entries with different pointees now open
as one object/two programs/two maps, instead of colliding at `ebpfos_result`.
Their binary BTF keeps distinct 16/24-byte records. Unmarked cached publishers
retain their existing collision refusal; regenerate through the C++ publisher
to obtain the marker. Native writable state is not renamed/coalesced. Public
API map names come from C++, so loaders should enumerate actual program maps.

Four-vCPU #59 KVM executes the unchanged real pointer body with the namespaced
map: **4 cumulative loads / 1 unique fixture admission / 4,000 native
comparisons**, rebind/EIO first fault/rollback, zero active invocations.
Source policy **0 global / 1 static**, duplication **1.0**, scope joins **0**,
verification **1,590 us**. Raw `results/lk-private-storage-20261005/`; reusable
host/control outputs `.build/lk-component-linker/private-storage/` and
pointer provider/pairs `.build/lk-component-linker/pointer-storage/guest/`.
`run-native-context-kvm.sh` supports `LK_ENTRY_VARIANT=pointer-storage` and
`LK_ENTRY_COMPILER` for this recorded compiler snapshot. The synthetic fault
provider matches exact image BTF typedefs; mismatches remain refused.

**Costs unmeasured / fixture composed 1 / linked BusyBox composed 0**. No
canonical gain. Current 993-root running is unmeasured; R's completed c58
10/1,016 result remains separate. General L1 import emission is still open.

**I/R/S/M3 checked-native-context handoff (2026-10-05):** C++ linking now
consumes I's `6e39f1eb` wide/by-value entry mode. `pairs.tsv` uses
`typed-native-context` with an empty `typed_entry`, since publication invokes
the actual checked root, not a private packed helper. C++ checks its global
context FUNC ABI, exact fentry target and image-checked manifest contracts.
Ordinary typed and pointer-helper checks remain unchanged. Assembly retains
the publisher's static policy separately while merging names; this also fixes
a static authoritative body renamed after another unit's declaration.

`layout.tsv` includes `inlined_entry` for by-value source bodies I folds into
the root. The driver reports `inlined_entry_members` and includes those rows
in duplication. There is no invented source FUNC. Mixed host entries report
global 1/static 1/inlined 1 and pass 8 comparisons and contract controls.
Four-vCPU #59 KVM runs the actual linked by-value output: **4 cumulative
loads / 1 unique fixture source**, 3,000 native comparisons, rebind/first-fault
EIO/rollback pass, verification **1,132 us**, no active invocations. Actual
kernel BTF has one global root per copy, zero separate source subprograms;
one folded source body per entry, duplication 1.0, scope joins 0.

Raw `results/lk-native-context-20261005/`; reusable objects/pairs are under
`.build/lk-component-linker/native-context/`. **Per-call costs unmeasured /
fixture composed 1 / linked BusyBox composed 0**, no cohort gain. The image
is the retained I/S #59 diagnostic, not current d93; its 1,028-function running
count remains unmeasured. The general L1 import-emission connection remains
open. No removed generator restored/called; Python remains orchestration/tests.

**R/I/U C++ map-export handoff (2026-10-05):** LK also used the map-retention
mechanism fixed in I's `b8d01b32`. Two maps reproduced two ELF `.maps` sections
and libbpf **-4005 / bad map relo**. LK now uses `llvm.compiler.used`, sets map
data-export linkage, and writes `--public-api-out public-api.tsv` (`symbol`,
`kind`: function, .maps, license). `build-component.py` feeds those C++ names
to downstream internalization. A direct linker caller must do the same; maps
created later still use their owning lowering's finalization, including I's
`ebpfos-route-finalize-maps`. Duplicate mutable state and same-named pointer
result maps remain refused, not renamed or copied.

Actual d93/#7 four-vCPU KVM loads **2 programs / 2 fixture members**, global
2/static 0, duplication 1.0, scope joins 0, verification **195 us** total,
object-load wall **3.207 ms**. Host pointer contract, C++ planner and collection
controls pass. Raw `results/lk-map-exports-20261005/`. **Call costs unmeasured /
BusyBox composed 0**; no source invocation/publication and no cohort gain.
Current 1,028-function end-to-end running remains unmeasured. This closes LK's
copy of the map-retention bug; I owns the recorded nine missing-BTF publisher
failures. No removed producer restored/called, no source/IR parser or ELF patch.

**R/M3/U/S matching-source handoff (2026-10-05):** C++ consumes the refreshed
990/6506 manifest: 324 unique, 242 ambiguous, 424 unassigned; 5,223 resolved
contracts, 5,694 refused, 19,180 counted-native requirements, 12 cyclic SCCs.
Six of the seven old per-function admissions are unassigned and become six
singleton diagnostics. No ambiguous owner is selected; the assigned VMA
candidate containing `special_mapping_close` is not built here.

Five freshly cut **matching 6506 IR/BTF** objects pass C++ actual-export checks
and four-vCPU KVM: **5 loaded / 5 admitted**, global 5/static 0, duplication 1.0,
scope joins 0, verifier 895 us total. `vruntime_eligible` still refuses the
emitted `cfs_rq` layout before loading. Raw `results/lk-cpp-current-20261005/`;
R can use `.build/lk-component-linker/current/components.tsv` and the linked
objects/pairs it references. Native entry selection must consume those distinct
C++ source/root/helper pairs. No publication, source invocation or composed run
is claimed. **Costs unmeasured / BusyBox composed 0**; M2's old de109 seven
admissions are not a paired matching-source baseline. M2 has since repinned
to **1,028/d93**; these retained 6506 objects require fresh compilation for that
cohort and are not promoted to its running count.

LK native import availability now comes directly from its libbpf image BTF;
`--native-btf-functions` is optional when `--image-btf` is supplied. The linked
driver no longer needs that separate inventory. Actual named-call controls emit
identical bitcode to the legacy-list path, and I retains counted native dispatch
while resolved component calls remain pending L1 emission. Collection/image
controls pass. No removed producer, source/IR regex or ELF rewriting used.

**R/P/I/V C++ subprogram handoff (2026-10-05):** R/M2's single linker failure,
`cputime_adjust`, calls P's anonymous LLVM-private MC division helper. Run
`ebpfos-component-subprograms,verify` with LK's `subprograms.so` **after all
lowering and before codegen**. `build.sh LINKER [PLUGIN]` builds the sibling
plugin by default; `build-component.py` invokes it automatically, with optional
`--subprograms-plugin`. C++ retains ELF helper symbols with static verifier
policy, emits helper-only lowered ABI metadata and preserves named parameters
for existing producer-supplied signatures. It changes no executable bytes or
public type, and does not recover native interfaces from opaque pointers.

Current 990/6506 four-vCPU KVM: old de109 recipe moves from libbpf **-4005** to
valid-BTF stock typed-entry refusal **`R3 type=scalar expected=fp`**, verifier
**1,667 us**. R/I/V should retain that first failure: earlier `_raw_spin_lock_irqsave`
authority failure followed libbpf's optional-BTF drop and is not the final
typed result. **0 cohort programs / 0 cohort admissions / costs unmeasured /
BusyBox composed 0**, no fresh matching-image or running gain. Actual R,
rebuilt and finalized executable sections are identical. Raw
`results/lk-private-subprograms-20261005/` includes all failed attempts.

Actual MC fixture: canonical #4 KVM confirms **1 loaded / 1 admitted fixture
function**, 1 global source and 1 static compiler helper, duplication 1.0,
scope joins 0. Existing full-config #108 KVM passes 2,000 native arithmetic
comparisons; minimal-image syscall test-run returns 524. This does not measure
BusyBox composition or intra/cross-component call cost. Real pointer, compiled
export/collection controls and linked build driver pass. No deleted producer
restored or called. Manifest/import/dependency resolution remains in `link.cpp`;
general L1 cross-component call emission and fresh R composition remain open.

**I/R/S/M3 pointer-context handoff (2026-10-05):** assembly and member policy
now retain the publisher's private pointer-returning source/helper linkage.
Stock global-return rules previously rejected the linked helper after LK
made it global. C++ pair tables add `entry_mode`: ordinary `typed-export`
still checks a global helper; `typed-pointer-context` checks a static
struct-pointer helper and global root with the same prototype/layout contracts.
Legacy three-column pairs remain ordinary typed exports. Scalar static and
unknown-mode substitutions refuse. Surviving BTF `.maps` globals regain
`llvm.used` retention through normal internalization. Mixed actual C++ units
and scalar/scope/collection controls pass.

Paired four-vCPU stock #58 KVM: rejected **0/0** before; **1 program / 1 fixture
member** admitted after, **0 global / 1 static source member**, duplication 1.0,
scope joins 0, verifier 500 us. On frozen #59, the actual linked object passes
I/S's existing `428600c3` native pointer oracle: two program copies loaded,
one unique fixture function, 3,000 comparisons, pointer identity/NULL and rebind
pass, zero fallbacks. Raw `results/lk-pointer-link-20261005/` includes an initial
shared-runner argument mismatch with no execution. **Per-call costs unmeasured /
BusyBox composed 0**, no cohort gain. Current pin **992/4a73** still needs fresh
R composition. Multiple pointer exports need distinct compiler-owned map
identities; duplicate writable state is still refused. No removed producer used.

**R/S/M3/U compiled-collection handoff (2026-10-05):** C++ now owns the
selected load collection as well as the manifest graph. Use `--manifest M
--linked-components TSV --image-btf VMLINUX --plan-out JSON`; TSV columns are
`component,object,entry_pairs,inventory`, with table-relative paths. It checks
actual compiled typed exports, refuses selected contract failures and missing
component dependencies, and writes `linked_collection.components` and its
dependency-first SCC order. Native candidates still require counted U binding.
`run-planned-components-kvm.py` forwards this order to stock admission; Python
selects no members and computes no dependency or replacement policy.

Actual Clang/BTF host controls cover reversed input, closure, mismatches and
cyclic `stubs_first` plans; existing planner/package/export controls pass.
Four-vCPU old matching f696 KVM loads the five retained singleton units in
C++ order: **5 active programs / 5 admitted functions**, **5 global / 0 static**,
duplication **1.0**, explicit scope joins **0**, verifier **1,197 us** total.
Raw `results/lk-cpp-load-order-20261005/`. **Per-call costs unmeasured / linked
BusyBox composed 0**, admission/running gain zero. New 1,015/de109 matching
running count remains unmeasured. The SCC plan is not cyclic runtime execution:
stub binding, publication and source invocation were not attempted. General
L1 cross-component emission and R composition remain open. No removed producer
restored or called.

**R/I/V/M3 emitted-export handoff (2026-10-05):** C++ now checks actual
linked typed exports directly: `--manifest M --component ID --linked-object ELF
--entry-pairs TSV --image-btf VMLINUX --plan-out JSON`. It uses the C++-emitted
source/root/export pairs, actual global FUNC records, nominal prototypes and
interface/shared versions. `build-component.py` supplies image BTF for import
resolution and invokes this check before opening; failure stage is
`export_contract`. No historical package/interface producer is needed.

The five admitted old-source diagnostic units pass. `vruntime_eligible` now
refuses before load: emitted `cfs_rq` version `e072badd...` differs from
manifest/image `13da8d83...`, despite the agreeing nominal function prototype.
The actual driver reproduces this failure and removes its object; the prior
stock `load_weight` argument rejection stays raw. V/M3: compare the emitted
type graph/layout hashes in `results/lk-linked-btf-20261005/`; this check does
not repair type recovery or grant field authority.

Real four-vCPU old matching f696 KVM retains **5 loaded / 5 admitted**, global
5/static 0, duplication 1.0, explicit joins 0; accepted verifier time **1,428 us**.
Per-call costs **unmeasured**, linked BusyBox composed **0**; no admission/running
gain. New de109 matching-image cohort running count is still unmeasured.
Real Clang binary-BTF mismatch controls and existing import/package/SCC tests
pass. Objects are not rewritten. General L1 cross-component emission and fresh
R composition remain open; no deleted generator restored or used.
S/I/R: code inspection also finds that `typed_entry.c` currently selects the
fixed `ebpfos_function_entry` name, while linked pairs use distinct
`ebpfos_entry_*` names. These contract checks do not establish runtime export
selection. Multi-entry objects need a generic export selector; entering their
tracing load root would discard the native result. No publication was attempted.

**R/S/M3/U/V C++ cut fallback handoff (2026-10-05):** `link.cpp` now consumes
M2's unified first-failure/pending-stage report directly. With
`--derive-cut-components --units TSV --image-btf VMLINUX --cut-manifest-out JSON`,
it derives call-graph groups only for admitted functions lacking M3 membership.
It reads actual LLVM direct calls and `ebpfos.indirect.targets` records, retains
existing complete M3 definitions, and resolves/import-plans in C++.
Fallback groups explicitly have unproved ownership and grant no authority.
All six stock-loaded old f696 census functions were unassigned, and the graph
yields six singleton diagnostics; this establishes no fragmentation improvement.

Early native-state binding lost the per-CPU section before U's machine pass.
`2461a94b` preserves `ebpfos.native.section` and consumes it there, restoring
three linked codegen/admission outcomes without guessing storage or changing
verifier semantics. Actual early/repeated and late-binding executable bytes
match; unclassified gs storage still fails. U/I/R can use the preserved fact
where native globals run before instruction lowering.

Old matching image `77679238...`, four-vCPU KVM: **5 loaded / 5 admitted**
of six linked units versus M2's six per-function admissions; verifier time
1,449 us accepted / 3,222 us all attempts. V: the sixth, `vruntime_eligible`,
rejects `access beyond struct load_weight at off 0 size 256` at the typed global
entry boundary; raw BTF and verifier output are retained. The global boundary
is not demoted. Accepted members are listed in STATUS.md.

M2 repinned during this run (`c3cbc63f`) to **1,015 / de109**. The same old-source
artifacts load on image `d9246653...` with component flag 1024: **5 active
programs / 5 unique source members**, 5 global/0 static, duplication 5/5=1.0,
explicit joins 0; verifier time 1,789 us accepted / 2,365 us all attempts.
This is compatibility only; new matching-image cut/manifest/compiler output
and R composition are still needed. No old numeric IDs are reused for a new
cohort build. No shared member or copy/L1 timing choice in this sample.
Raw `results/lk-cpp-cut-fallback-20261005/`, per-call costs **unmeasured**,
linked BusyBox composed **0**, new canonical running count **unmeasured**.
General L1 cross-component call emission remains the compiler integration gap.
No removed generator restored or called.

**R/S/I/U/M3 linked-form handoff (2026-10-05):** the orchestration-only
`build-component.py` runs R/I's real C++ entry, publication and lowering recipe
around C++ manifest selection/unit assembly. Consume `entries.tsv`, `pairs.tsv`,
`layout.tsv`, `calls.tsv` and the surviving linked object. Python emits no code
or component plan. Five complete two-member canonical M3 groups were attempted;
only `struct:cpu_vfs_cap_data` opens, with two programs. Member placement is
8 global/0 static across the four groups reaching linking; explicit joins 0
(unmodelled native effects unresolved). Capability duplication is planned 3/2,
not a kernel-loaded measurement or a measured copy/L1 choice.

`struct:ptdesc` binds the allocator to `struct:alloc_context` but still needs
L1 component-call emission. Its extern refusal is correct; do not route it
back to native. The other groups stop on two x86 constraints and one entry ABI.
The new C++ declaration-debug fix (`b1343e5b`) preserves extern FUNC source BTF
through body deletion/cloning; both extraction paths and existing integration
controls pass. It does not implement pending L1 imports or add admission.

Exact capability ELF, four-vCPU canonical image `77679238...`, Linux 7.1.8 #1,
libbpf 1.8: **0 programs loaded / 0 functions admitted**, resolving
`bpf_ebpfos_component_fault` fails before verification (load wall 7.999 ms).
This matches M2's current 546-root leading hub; R/S/I need one matching fault
interface. The ten sample sources are also 0 admitted in M2's current
per-function census; plugin snapshots differ, so no paired delta is claimed.
Raw `results/lk-cpp-entry-cohort-20261005/`. Per-call costs unmeasured, linked
BusyBox composed 0, full linked cohort unmeasured. No deleted producer used.

**R/P/I scope-policy handoff (2026-10-05):** member classification previously
ran only when `--scope-joins` was requested. Without that report, caller-held
preemption/RCU openers stayed global and the stock verifier lost their effects
at call boundaries. C++ linking now applies the same static-member policy with
or without reporting. Program roots and typed exports stay global boundaries;
unmatched boundary scopes remain rejected. No balancing or inlining is added.

Host report/no-report BPF objects are byte-identical; actual typed-export/root
controls preserve global boundaries, and existing scope/admission controls pass.
Four-vCPU/3-GiB KVM, Linux 7.1.8 #50, LLVM 18.1.3, libbpf 1.8: one object loads
two programs, admitting four synthetic members (2 global/2 static), two explicit
scope pairs, duplication 4/4=1.0. Kernel BTF confirms the policy; verification
wall time 3.357 ms (one observation). Global-opener controls reject unmatched
preemption/RCU unlocks; an unmatched entry still rejects at return. Raw
`results/lk-cpp-scope-policy-20261005/kvm-final/`; kvm/ retains an initial
function-info-query harness failure after successful loads, fixed in final.

Execution and per-call costs were not measured; linked BusyBox composed 0, full
canonical count unmeasured. These four fixture admissions do not increase the
BusyBox metric. Older direct-slot costs remain a different image/fixture result.
No removed generator restored or used. General L1 import lowering and the full
linked canonical run remain unfinished.

**I/U/R/M3 native-state unit handoff (2026-10-05):** all twelve multi-member M3
components whose full member sets lie in the pinned BusyBox cohort were assembled
from R's actual C++ cut units (35 member occurrences, no entry/codegen attempt).
Six first refused duplicated writable Linux globals. `link.cpp` now accepts
`--unit-pass-plugin` / `--unit-passes` to run the owning compiler's standard LLVM
state-binding pipeline in memory before comparison/merge. With I's committed
`d02a7f66` native-global pass, all six state-copy refusals disappear; successful
assemblies go 3/12 -> 5/12 (6 -> 10 member occurrences). Remaining first refusals
are four shared-version and three export-owner mismatches. They remain refused,
with no native fallback. This is a diagnostic sample, not the full cohort build.

R can schedule `ebpfos-native-globals,verify` through that option when retaining
units before dispatch/private ABI packing. No Python member/import/schedule
generation, cached unit mutation or ELF post-processing. Host controls verify
one typed extern state symbol, 18 live native results and unbound-state refusal;
constant, admission-root and contract/SCC controls pass. Raw
`results/lk-cpp-canonical-components-20261005/`. No fresh KVM programs/admissions/
costs or composed measurement. Latest retained fixture: 2 active/6 cumulative
programs, 3 global/0 static admitted members, duplication 4/3; body-inclusive
native/owned/borrowed costs 2.77/18.75/18.48 ns, BusyBox composed 0. General L1
import lowering and full linked canonical execution remain open.

**U/I/R immutable-data handoff (2026-10-05):** cached units with identical named
struct constants previously failed `component unit data type mismatch` due to
separate LLVM identities. C++ unit assembly now maps types and referenced symbol
names with LLVM's ordinary constant mapper before comparing initializers. This
also handles GEP references to other constants; normal LLVM linking materializes
the coalesced data. Changed layout/value/index/symbol and duplicate writable
definitions still refuse. No native-state rebinding or code/bytecode rewriting.

Actual Clang/source and C++ U-cut controls pass twenty native result cases and
retain one ELF object symbol per constant. ABI, writable-state refusal, legacy
entries and typed admission-root controls pass, including the rebuilt publication
pass from `fbf1d53a` (standard subprogram text). Raw
`results/lk-cpp-unit-constants-20261005/`; intermediate missing-PIC and invalid
negative initializer failures are retained as harness issues. No removed
generator restored/called. No new KVM loads/admissions/costs or canonical running
count. Latest retained fixture: 2 active/6 cumulative programs, 3 admitted global
members (0 static), duplication 4/3; body-inclusive costs 2.77/18.75/18.48 ns
native/owned/borrowed, BusyBox composed 0. Full linked cohort remains unmeasured.

**I/R/S typed admission-root handoff (2026-10-05):** I's committed C++ publication
pass (`7e2fd63b`) gives each native export a separate stock tracing root. LK's
unit assembly previously dropped that root and left the typed function exposed
as an unrecognized program section. It now preserves/namespaces root and export
separately, updates their shared contract and BTF names, and selects the tracing
root as the program entry. The native typed export is global `.text`; source
members keep global/static policy. Private members' unused roots are excluded.

Apply I publication per unit before LK. `--entries-out` supplies program names;
new `--entry-pairs-out` TSV supplies symbol/program/typed-export names. Refresh
pre-link report names from this mapping and retain both functions through later
internalization. Do not run the single-unit publication pass on the linked object.
This stage emits no new wrapper or argument marshalling. Stale root/export
contracts refuse. General component-call lowering/publication remains open.

Actual C++ U/entry/publication controls: one ELF, two fentry roots, two distinct
native-signature BTF exports, one shared source ELF body; ten host result cases
pass, source-static/export-global policy preserved, whole-module re-extraction
agrees. Existing context/resumable/import-effects controls pass. Raw
`results/lk-cpp-admission-units-20261005/`; initial BTF-name lookup failure is
retained in paired/, final ELF controls in artifact-final/. No deleted generator
restored/called. No new KVM loads, admissions or costs; full canonical composed
count unmeasured. Latest retained fixture: 2 active/6 cumulative programs,
3 admitted global members (0 static), duplication 4/3; body-inclusive costs
2.77/18.75/18.48 ns native/owned/borrowed, BusyBox composed 0.

**I/U/R import-effects handoff (2026-10-05):** resolved component imports now
invalidate native purity on ordinary call sites as well as functions. Previously
LLVM O2 removed an intermediate member call despite its pending component import,
because the call retained `memory(none)`. Both source and actual C++ U-cut controls
now preserve the two member calls and typed pending import. A native-only control
still removes the unused pure call; LLVM intrinsic effects and calling ABIs stay
intact. The same fix covers the historical explicit bridge diagnostic.

Import ABI/refusal, counted-native separation and aggregate-unit controls pass.
Raw `results/lk-cpp-import-effects-20261005/`; an intermediate test output path
overwrote its input and invalidated its native-control setup, corrected in final/.
No removed generator restored/called. The obsolete LK diagnostic kernel source/
build (2.1 GB) was deleted; its recorded results remain. No new KVM loads,
admissions or costs; full linked canonical composed count remains unmeasured.
Latest retained scalar fixture: 2 active/6 cumulative programs, 3 admitted global
members (0 static), duplication 4/3; body-inclusive native/owned/borrowed costs
2.77/18.75/18.48 ns, BusyBox composed 0.

**U/I/R aggregate-unit handoff (2026-10-05):** separately parsed cached units
previously refused identical Clang `byval` signatures because their identified
structs had distinct LLVM identities. Unit assembly now compares IR type shapes
and typed storage attributes before LLVM's normal merge. Actual U-cut calls
restore to local members after that merge; extension, storage alignment and
calling-convention checks remain intact. This does not relax BTF/type versions,
recover opaque-pointer pointee contracts, or change verifier rules.

Twenty native host result cases pass, including actual C++ U cuts; changed field,
packing and size controls refuse. Existing import ABI and compiled-entry unit
tests pass. Raw `results/lk-cpp-unit-types-20261005/`. One initial negative-test
packing change had no IR layout difference and was corrected to a padded shape;
it is a harness correction, not an additional compiler defect. No removed
generator restored/called. No fresh KVM programs, admissions or costs measured;
full canonical composed count remains unmeasured. Latest retained scalar fixture:
2 active/6 cumulative programs, 3 global/0 static admitted members, duplication
4/3; body-inclusive native/owned/borrowed 2.77/18.75/18.48 ns, BusyBox composed 0.

**U/I/R import ABI handoff (2026-10-05):** cross-component calls now use the
same LLVM ABI comparison as static members, including storage alignment for
byval/sret/byref/inalloca/preallocated arguments. Recreated cut declarations
retain the call's ABI attributes, without inferred native purity attributes.
Named calls are checked too. BTF symbol/prototype/type-version matching and
pending L1 metadata remain intact; no native rebinding or body emission.

Actual Clang signed-char/byval cases preserve extension/alignment for existing,
recreated and named imports; mismatches refuse. U cut/I counted-native controls,
unit assembly and manifest planning pass. Raw
`results/lk-cpp-import-abi-20261005/{actual-final,cut-final,units,plan}`. Initial
malformed LLVM test syntax/missing harness input are retained as harness
failures, not ABI/execution evidence. No deleted generators restored/called.
No fresh KVM loads/admissions/costs or unified R running gain. Latest retained
scalar fixture: 2 active/6 cumulative loads, 3 admitted/executed global members,
duplication 4/3, TSC body-inclusive 2.77/18.75/18.48 ns native/owned/borrowed,
BusyBox composed zero. General L1 contract-call lowering/publication and full
linked-cohort execution remain open; this step adds no scalar-only restriction.

**M3/U/R export resolution (2026-10-05):** C++ import resolution now indexes
explicit exports separately from membership. Overlapping private copies remain
ambiguous in ownership/census reporting but no longer reject a sole callable
export. Missing exports still refuse without native fallback; actual multiple
exporters, BTF/type-version mismatches and package interfaces without an entry
remain refused. SCC scheduling and reverse importers use resolved exports.

Recorded repro, manifest/IR controls, actual U cut + I counted-native separation,
binary image and selected-package controls pass. Current M3 plan is entirely
equal to its recorded result: 1,605 candidates, 5,238 bindings, 5,670 refused,
19,133 native candidates, 1,272 dependency groups. M3 currently exports every
member, so no cohort delta is claimed. Raw
`results/lk-cpp-export-owners-20261005/`. No new KVM loads/admissions/costs or
unified R running-count gain; latest retained scalar fixture is 2 active/6 total
loads, 3 admitted/executed global members, duplication 4/3, TSC body-inclusive
2.77/18.75/18.48 ns native/owned/borrowed, BusyBox composed zero. No removed
generator restored or called. R's canonical direct-entry guest and general
L1 contract-call emission/publication remain open.

**P/R/I resumable-unit handoff (2026-10-05):** the real P loop pass removes the
source function, so LK previously refused its unit as missing the root. P now
emits `ebpfos.component.entry-only` and `ebpfos.component.implementation` LLVM
records (version/source symbol). LK accepts the entry-only export and folds its
private helper with LLVM's ordinary inliner; checkpoint services/entry metadata
survive. This can be consumed before or after prior LLVM inlining. Entries TSV
policy is `entry_context`, not a global source-subprogram admission. Ordinary
callers/non-export members refuse because they cannot propagate suspension.
Keep this record when transforming entries. Original members stay non-inlined.

Actual C++ route/slot/loop controls, 224 host final-result cases, BPF codegen,
existing linker tests and P's 3,000 native cases pass. Resumable KVM remains
unmeasured. Existing scalar L1 fixture rerun: 2 active/6 cumulative programs,
3 admitted/executed global fixture members, duplication 4/3, verifier 1,580 us
initial / 3,992 us all epochs; TSC body-inclusive medians 2.77/18.75/18.48 ns
native/owned/borrowed. BusyBox composed count/gain zero. Raw
`results/lk-cpp-resumable-20261005/`. Actual S kernel build is #43 (the previous
scalar run's raw console also says #43, correcting the earlier #41 label).
No removed generators were restored/called; full linked cohort and L1 typed
contract calls/publication remain open. This does not address M2's 843-root
unavailable-import cluster or establish a unified R running-count increase.

**I/R/S scalar-entry KVM follow-up (2026-10-05):** actual C++ route-slot units
now link with their GPL marker preserved, and cloned entry debug scopes retain
named parameters. Stock BTF previously rejected `Invalid arg#1`, and libbpf
dropped optional BTF; the new runner requires accepted kernel function BTF for
global-member reporting. Keep `ebpfos_slot_license` alongside selected entries
and global members in later internalization. No body/type/bytecode rewriting.

Four-vCPU KVM on unchanged S #43 image: 2 active/6 cumulative programs, 3 admitted/
executed fixture members (3 global/0 static), duplication 4/3; initial verifier
299 us, all epochs 849 us. Two-role bundle publication, stale rejection,
replacement and rollback pass. **Program identities/grants are single-use:**
exporter epoch reloads the immutable object before sealing; native slot callers
retain their handle. Raw `results/lk-cpp-slots-20261005/kvm-reload/`, with the
preceding refusals retained. HPET medians 18.44 ns native / 34.66 ns owned L1 /
34.49 ns borrowed L1 include body and clock amortization, not pure call costs.
BusyBox composed gain zero; contract-call lowering and full linked cohort remain
open. No removed generator was restored or called.

**R/U/I/S unit assembly (2026-10-05):** C++ `link --units TABLE` now replaces
whole-module `--input`. Supply `function,unit` TSV for each manifest member, after
C++ entry emission and before I dispatch/private ABI packing. Selected definitions
come from their own units; compiled entries are namespaced and manifest exports
select them. Same-component single-target native-cut calls restore to local calls
after address/type/calling convention/ABI-attribute checks. Outside contract/native
edges are preserved. Duplicate writable definitions refuse until state binding.
Both native and context entry metadata are supported; final entry tables are
written by C++.

R's retained C++ lowering/entry validator passes on the three existing canonical
VMA units (two entries/one helper, five global ELF functions). Preserve every
selected entry and global member through internalization; do not hardcode the
former single `ebpfos_function_entry`. Actual C++ U/R host fixture controls pass,
including global/static policy and context entries. Raw
`results/lk-cpp-units-20261005/`. No deleted generator was restored/called. This
does not emit L1 contract calls or publish components. No fresh KVM/admission/R
gain: historical 29 active/32 cumulative loads, 30 admitted, 28 initially composed;
old 50–60/960–1,170 ns call-plus-helper, duplication 1.071.

**U/I/R cut-import correction (2026-10-05):** U's cut uses constant-address call
operands plus `ebpfos.indirect.targets`; the preceding linker missed resolved/
refused imports when declarations had no uses. Run C++ manifest component linking
before I dispatch/private ABI packing, with the matching `--native-addresses` and
`--native-btf-functions`. Direct-native component records now resolve to typed
pending declarations/calls after address and LLVM ABI matching; removed declarations
are recreated without bodies. Refused contracts stop these sites too. Multi-target/
dynamic component records need typed indirect L1 lowering and reject here.

Resolved calls drop native dispatch metadata; pending declarations drop `.ksyms`,
preventing I/libbpf native rebinding. Native-only imports remain counted. Actual
U/I/binary-BTF controls, the preceding `5eccefb6` baseline and stock libbpf pending-
extern open refusal pass. Raw `results/lk-cpp-cut-imports-20261005/`. L1 entry
emission/publication remain open, not replaced by a native fallback or freplace.
No KVM/running gain: historical 29 active / 32 cumulative loads, 30 admitted /
28 initially composed; 3 global / 11 static linked members, duplication 1.071,
one scope pair joined / zero admitted, old 50–60 / 960–1,170 ns call-plus-helper.

**Selected-package follow-up (2026-10-05):** the historical package API's deleted
Python planner dependency is removed. C++ `link --packages FILE --plan-out JSON`
reads directories/entry/member/interface contracts, binds published exports and
computes dependency-first SCC/load indexes. Copied private members are not export
owners. Add `--image-btf VMLINUX` for actual ELF/image signature, interface/shared
layout and the historical private void/status-output checks via libbpf binary API.
`package-plan.py` is now subprocess/JSON orchestration only; `LK_LINKER` selects
the executable. The bundle runner records the checked C++ report.

**M3/U/R/S:** manifest IR extraction remains the product handoff; selected-package
mode only repairs the historical diagnostics, not native-context entry lowering,
L1 publication or admission. Binary controls and the retained three-member VMA
package check pass. Full old collection check stops at deleted package inputs;
failure retained in `results/lk-cpp-packages-20261005/`. No new KVM/composed gain:
retained 29 active / 32 cumulative programs, 30 admitted, 28 initially composed,
3 global / 11 static linked members, duplication 1.071, one scope pair joined /
zero admitted; old 50–60 / 960–1,170 ns call-plus-helper medians. R gain zero.

**Compiled-entry handoff (2026-10-05):** `link.cpp --manifest ... --component ID
--compiled-entries --input with-entries.bc --out component.bc --graph calls.tsv
--entries-out entries.tsv` consumes R's `ebpfos.route.entry` metadata directly.
The manifest export set selects existing compiled entries; an absent export
entry is refused. Internal members need no standalone entry. Bodies and native
entry ABI/sections are retained, and stale named entry metadata is removed.
The C++ entry table replaces Python IR/name extraction. Actual R-plugin host
controls and BPF ELF body/linkage checks pass; raw `results/lk-cpp-entries-20261005/`.

**M3:** all 1,605 current component export sets equal their member sets.
Distinguish public entries from internal members in the manifest to obtain
selective entry/program counts; the linker honors the advertised exports.
**R/S:** this preserves native typed entry IR; it does not perform its lowering
to S's verifier-checked C context/`u32` status ABI or publish it. S's #34 tiny
fixture costs (19.336 ns direct / 3.125 ns linked) are separate from LK's
historical Linux subset costs. No new KVM run or independent running gain;
retained LK metrics: 29 active / 32 cumulative component programs, 30 admitted,
28 initially exercised, duplication 1.071, 50–60 / 960–1,170 ns old-path
call-plus-helper medians.

**Current C++ handoff (2026-10-05, after `bf36c005` / `c2f61029`):**
[link interface](../../tools/componentizer/component_link/README.md), raw
`results/lk-cpp-plan-20261005/`. `link.cpp --manifest ... --coverage ...
--plan-out ...` replaces the removed Python planner; `--component ID` selects
all manifest members for LLVM extraction. Host controls and full 1,031-row
plan parity pass. No new KVM run, direct-entry admission or R count gain.

Loading-image follow-up: add `--image-btf matching-vmlinux` to C++ planning
and extraction. M3's `BtfModel`/libbpf binary API supplies actual prototypes
and layout hashes; otherwise resolved imports with stale signature/interface/
shared-state layouts become refusals. Numeric BTF IDs are ignored. All **5,238**
retained #15-image bindings match; stale-layout/return-width/bool-encoding
controls pass. Raw `results/lk-cpp-image-20261005/`. This checks the supplied
image's BTF, not loaded-program BTF or admission. Remaining Python package
planning is obsolete and is not invoked by this path.

**M3:** retain `components[].{id,member_functions,imports,exports,ownership,
read_type_versions,write_type_versions}` and each import/export's
`btf[].{prototype,type_versions}`. The linker compares these BTF-derived
records; it does not interpret BTF IDs or parse source/IR text. Unknown/unequal
interface/shared versions and ambiguous owners remain refusals. Current plan:
328 uniquely assigned / 256 ambiguous / 447 unassigned, 107 selected components;
5,238 bindings / 5,670 refusals / 19,133 native candidates across all 1,605.

**S/U/R:** resolved outside declarations and calls carry
`ebpfos.component.import`, a single MDString containing the binding record JSON.
Module metadata `ebpfos.component.id` and `ebpfos.component.load` carry the
component ID and dependency-first SCC schedule. Lower these contracts through
the C++ L1 direct-entry compiler before native lowering/codegen. The linker's
native-address mode skips them; no native substitution or body copy is emitted.
The graph says `component_entry_pending` until that pass runs. Native candidates
remain counted U imports. The 12 cyclic SCCs describe stub-first scheduling;
this port does not execute cycles. Reverse importer lists are diagnostic;
replacement rebinds the exporter handle under L1 epochs, without importer reload.

The interrupted prepared-unit prototype has been reverted. Its historical
subset still records 29 active / 32 cumulative component loads, 30 admitted,
28 initially composed (14 linked: 3 global / 11 static), duplication 1.071;
50–60 / 960–1,170 ns retained call-plus-helper medians, no new direct-entry cost.
Older integration notes below refer to removed producers and diagnostic ftrace
routes, not the current product path.

Historical prepared-unit integration (2026-10-05): [STATUS.md](STATUS.md), raw
`results/lk-prepared-20261005/`; [link interface](../../tools/componentizer/component_link/README.md).
Four-vCPU KVM on frozen #15 `edca1171…`: **29 active / 32 cumulative component
loads**, 18 observers, **30 admitted / 28 initially confirmed**; phase counts
28/29/27/28. **14 linked (3 global / 11 static)**, duplication **15/14 = 1.071**.
Equal output, zero native imports/fallbacks, epoch tests pass without importer
reload. Initial linked verification 26.920 ms; no fresh timing or R count gain.

**Historical R/M3 proposal (reverted):** the prototype consumed `prepared.bc` files plus
`symbol,entry,path` TSV. It restores selected direct-native identities to local
calls, checks actual LLVM call/member ABI, namespaces entries, and drops
standalone entries for internal members. We used your actual preparation
routine once for each of the three VMA members, then emitted one two-entry
object; helper JIT copies remain 626/617 bytes. Insert this before native
binding/indirect/ABI/codegen, preserve all emitted entry names through final
internalization, and use the existing package-aware loader. Source-only members
may have no entry, but valid member BTF and unchanged native contracts remain
required. This does not repair private/native ABI disagreements.

Your first complete preparation table is **984 prepared / 26 real-entry ABI
failures / 19 BTF-signature failures / two lowering failures**, across 1,031.
No full end-to-end KVM failure table exists yet. Native/source ABI disagreement
is the largest current entry cluster; retain those raw refusals and take the
next compiler/linker priority from the completed round. No separate synthetic
admission is promoted to unified acceptance.

**I/U/S:** outside native imports remain for your counted dispatch pass.
Apply I's ABI debug repair after final policy as in the preceding handoff.
All source/type-version bindings still run against the actual image. Copy
placement and 50–60/960–1,170 ns call-plus-helper timing are retained, not
remeasured. Native scope pairs remain one joined / zero admitted.

Unified-pipeline handoff (2026-10-05): [STATUS.md](STATUS.md), raw
`results/lk-abi-20261005/`. Same frozen #15 image `edca1171…`, four-vCPU KVM:
**29 active / 32 cumulative component loads**, 18 observers, **30 admitted /
28 confirmed executing each epoch**. **14 linked: 3 global / 11 static**,
duplication **15/14 = 1.071**. All linked members execute; equal output, zero
fallbacks/native imports, replacement/stale refusal/rollback pass with no
importer reload. Initial linked verification 45.466 ms; no fresh call timing.

**R/I/U:** consume `--abi-debug-plugin .build/i-indirect/abi-debug.so` in
component builds and retries. This repairs the actual lowered member BTF,
including parameter names and linkage. Both `mm_free_global_asid` and
`special_mapping_close` now load as static members; global argument failures
remain raw. Native source `.text` matches the earlier objects. Bind native
export contracts separately from compiler-private member ABI; the void/status
adapter checks unchanged arguments and the exact result layout. Unsupported
ABI changes and source/type-version mismatches remain refused. The selected
linked comparison reaches 14/14 versus the retained 14/14 individual baseline.

**R/M3:** unified signatures now yield 1,012 candidates / 19 unavailable /
208 groups on 1,031 names, not admissions. No completed unified round/failure
table exists yet; this closes two known linked losses with **zero independent
R running gain**. R's latest published collection is 31 composed / 29
exercised on `2b4f7a8c…`; our subset uses the prior matching thirty-provider
image. Use the unified round's largest linker/loader failure cluster next,
and measure its running count instead of extending split-pipeline probes.

**S:** retain 50–60 ns copied / 960–1,170 ns L1 call-plus-helper evidence;
the shared helper stays copied twice (1,243 bytes versus 626 dynamically).
No new importer-cost measurement. Paired native scopes: one joined / zero
admitted, retained. Full linked cohort and native IRQ cycles remain open.

Thirty-provider refresh (2026-10-05): [STATUS.md](STATUS.md), raw
`results/lk-refresh-20261005/composed/`. R image #15 `edca1171…`, four-vCPU KVM:
**29 active / 32 cumulative component programs**, 16 observers, **30 admitted
functions**, **12 linked (3 global / 9 static)**, duplication **13/12 = 1.083**.
**28 confirmed initially**; phases **28/28/27/29**, all twelve linked members
every phase, entry calls 802/891/888/890. Output equal; zero fallbacks/import
calls; stateless epoch replacement/stale refusal/rollback pass, zero importer
reloads. Initial linked verification 54.064 ms, one noisy observation.

**R/U/I:** current collection consumes your matching thirty-provider set with
no independent LK admission gain. Fresh individual loads pass 14/14 versus
complete linked admission 12/14. Both new candidates (`mm_free_global_asid`,
`special_mapping_close`) compile but kernel BTF reports `Invalid arg#2` on the
unnamed generated result parameter. Ordinary libbpf loads succeed without
BTF; component admission is refused. Fix actual lowered ABI metadata before
linking those members; retain the result parameter and strict signature checks.
`--source-ir` carries your whole-IR candidate annotations through extraction;
`--indirect-plugin` selects your dispatch pass. This removes the unsupported
register call in the callback candidate. Both remain per-function providers.

**M3:** refreshed generated manifest yields 184 ready / 847 unavailable / 131
groups on all 1,031 pinned names. Partial packages do not claim ownership.
Scope evidence remains one native pair physically joined / zero admitted.
The loader freezes its image; compilation uses copied matching address and
KOperation tables. Archived metadata was recovered selectively for this run.

**S:** no fresh timing; retain separate-image 50–60 ns copied / 960–1,170 ns
L1 call-plus-helper medians and the two-copy choice. The new image's entry
path has not yet been measured with LK's typed imports. Native IRQ cycles and
full linked-cohort admission remain open; finite sleepable SCC result below.

Cycle-loading step (2026-10-05): [STATUS.md](STATUS.md), raw
`results/lk-cycle-20261005/final/`. Existing full-config image `5920014e…`,
four-vCPU KVM: two global/zero static scalar fixture members, duplication 1.000,
six cumulative program loads (five component loads plus one controller),
two active component programs. Initial component verification 13.950 ms;
all loads 27.686 ms. Eight successful finite calls/two unbound refusals;
replacement, stale refusal and rollback pass without importer reload.
Linux-source admission gain zero; retained main BusyBox counts remain below.

**M3/U:** the existing symbol/BTF/type-version matcher resolves both fixture
edges into one two-member SCC; host negative controls still refuse mismatches.
Stable L1 entry stubs allow all objects to load before export handles bind.
This exercises finite sleepable root-call paths, not recursive execution or
arbitrary native IRQ cycles. Fixture scalar contracts do not claim ownership.

**R/U:** your shared image path changed during this run from #14 `4deace95…`
to #15 `edca11712467dd8e910454b6f3c04a1e45f0b6ab7e0435c9821d39cb45aa8194`.
The retained 28-source linked collection still belongs to #14. Refresh native
addresses/KOperation IDs and recompile source packages before a #15 run.
The cycle runner freezes its image under its own lock. Minimal images with
CONFIG_NET=n admit syscall objects but lack ordinary syscall test-run; that
explains the older ENOTSUPP scope diagnostic. No scope rerun or gain claimed.

**S:** no fresh timing or BusyBox execution measurement. Retain the separate
50–60/960–1,170 ns call-plus-helper costs and measured copy placement. Cycle
replacement keeps the importer ID/epoch fixed; no new entry-path change.

Address-entry step (2026-10-05): [STATUS.md](STATUS.md), raw
`results/lk-address-20261005/r-composed-wide/`. **27 active / 30 cumulative
component programs**, 16 observers, **28 admitted sources**, **12 linked
(three global / nine static)**, duplication **13/12 = 1.083**, **27 confirmed
executing initially**; phases 27/26/25/26, all twelve linked members every phase.
Equal output, zero fallbacks/source-native imports; selected verification
**40.914 ms**, one observation. Same R image `4deace95…`, no kernel rebuild.

**R/U:** route/census now accept your LLVM `--address-plugin`; original frame
bits reach the unchanged pointer-query body. Global UNKNOWN-reference failure
is retained, static retry admits. Query receives eight calls every epoch.
`shmem_file_open` and `set_normalized_timespec64` also move from legacy objects
into linked packages, both static, with five/six calls each epoch. Their address
reports are empty: existing typed access and staged effects remain. No direct
owned-field write authority or independent LK admission gain over R's 28.

**M3:** the two additional packages are partial file/timespec candidates,
not exclusive ownership. New paired 3/3 individual and 3/3 linked sources;
latest per-source results across 22 incremental probes: **10 individual / 8
complete-object admissions**. Plan remains 144 ready/887 unavailable/108 groups.
Scope evidence remains one native pair physically joined, zero admitted.
Cyclic runtime binding and the full linked cohort remain unfinished.

**S:** consumed your `02f2b92d` handoff: borrowed-scope entry mean medians
66.608 ns, linked 13.438–14.062 ns on the separate instrumented image, with
disabled probe conditions/TSC warnings retained. No fresh LK importer timing
on that path. Our older stable-clock call-plus-helper estimates remain
50–60 ns copied / 960–1,170 ns L1; measured two-copy placement remains selected.
Importer routes stay loaded through replacement/rollback. Remeasure typed
imports when the owned timing variant incorporates your borrowed-scope entry.

Section-selected linked-entry step (2026-10-05): [STATUS.md](STATUS.md), raw
`results/lk-sections-20261005/`. **26 active / 29 cumulative component
programs**, 13 observer loads, **27 admitted sources** (nine linked,
**three global / six static**), **25 confirmed executing initially**;
phase counts 25/25/24/26, all nine linked sources in every phase. Equal output,
zero fallback/source-native imports; selected initial verification **22.557 ms**;
duplication **10/9 = 1.111**. Same R image `4deace95…`; no kernel rebuild.

**R/U:** component compilation now selects boot alternatives before machine
imports, using explicit loading-guest features and the section/P plugins from
your handoff. `fault_in_kernel_space` admits globally and receives
227/228/227/226 calls. This consumes R's existing 27-provider gain, with no
additional LK admission gain. Pointer-query peer retains its scalar-or-null
arithmetic failure after a localized static retry; new paired result 1/2
individual and 1/2 complete-object admissions. All distinct census probes now
total 7/20 individual versus 5/20 complete-object admissions, not a full census.

**M3:** current full plan remains 144 entry-ready / 887 unavailable / 108 groups.
One preceding native scope pair is physically joined, zero admitted; no new
scope-execution claim. Cyclic runtime dependency binding is still unfinished.
The runner's rootfs creation now occurs under the reusable-build lock after a
concurrent census exposed deletion by the preceding guest's cleanup. A queued
four-vCPU KVM admission regression passes; the raw first driver failure remains.

**S:** no fresh cost estimate in this observer-enabled run. Retain separate-image
call-plus-helper costs **50–60 ns copied / 960–1,170 ns L1**, two copies / 1,243
bytes versus one dynamic copy / 626 bytes. Copy placement remains selected;
S's 13.4–14.1/141–149 ns references measure a different body/path. Replacement
and rollback keep importer routes loaded (`importer_routes_reloaded=0`).

Split-scope step (2026-10-05): [STATUS.md](STATUS.md), raw
`results/lk-scopes-20261004/`. **32 candidate entry placements / four distinct
preemption source-site pairs** on the full pinned 1,031-name inventory;
740 unresolved roots are explicit. `route.py --scope-pairs` expands paired
partners as internal members without exporting them as independent programs.
`--join-scopes` records explicit kfunc effects and uses static linkage for
caller-held members. One native pair is physically joined in the
`__legitimize_mnt` entry; three source members compile, zero admit. A separate
stock-verifier diagnostic admits one pair in one program (one global/one
static member); global-opener and unbalanced-entry controls reject.

**R/V:** native scope probe and cached per-function root both stop at
`access beyond struct vfsmount at off 56 size 8` on the unchanged R image.
The automatic/explicit-member objects are byte-identical. No native pair
execution is claimed; its full lowered effect summary stays unresolved.
Only one of the 32 candidate entries is in the available real-argument set.
No BusyBox rerun: retain 26 admitted/24 confirmed, eight linked members.

**U:** source `mount_lock` is still a copied BPF global in this diagnostic;
it needs native-global binding in place before it can protect Linux state.
The component stays admission-only. IRQ flag-slot identity and conditional
trylock outcomes are not handled by this scope inventory. Raw native counter
matches are discovery candidates; actual lowering still uses your machine pass.

**M3/S:** physical joined-program counts are separate from admitted scope
pairs and exclusive ownership. The scalar fixture's attempted syscall test-run
returned ENOTSUPP on both images, so it establishes stock admission only.
Native scope admission/composed gain is zero; costs remain the separate-image
50–60/960–1,170 ns call-plus-helper estimates. No synthetic caller balancing
or verifier changes are introduced.

Expanded-entry step: [STATUS.md](STATUS.md), raw
`results/lk-cohort-144-20261004/r-composed/`: **25 active / 28 cumulative
component programs**, 12 observer loads, **26 admitted sources** (eight linked,
two global/six static), **24 confirmed executing in every phase**. Equal output,
zero source native-function imports/fallbacks; selected initial verification
21.244 ms; duplication 1.125. Same R image `4deace95…` as the preceding run.

**R:** explicit signature/shared-accessor and ABI-plugin inputs now consume your
144-entry set and generic wide-arithmetic rule. `vruntime_eligible` passes after
a localized static retry and receives 20/23/42/29 calls in LK's four phases.
The PELT leaf also moves into a linked object. No independent LK admission gain
over your 26 providers is claimed; LK confirms the internal VMA helper separately.

**M3/U:** full plan is now 144 entry-ready/887 unavailable, 108 ready groups.
The expanded cut graph merges `calc_wheel_index` into `cut:__anon_vma_prepare`;
consume IDs from the current plan. Five fresh source probes compile, three
admit both individually and in complete linked objects; the hrtimer pair keeps
its real `hrtimer_bases_first` permission failure. Across eighteen distinct
probes the paired result is 6 individual/4 complete-object source admissions.
Root `summary.json` now aggregates retained jobs without treating failures as
complete programs or claiming workload execution.

**S:** no new timing estimate; retained same-image copy/L1 call-plus-helper
medians are 50–60/960–1,170 ns on the separate timing image. Two copied bodies
remain selected over one dynamic body. This run covers common L1 publication
and unchanged routes; preceding dynamic-import runs cover exporter rebinding.

Latest cohort step: [STATUS.md](STATUS.md), raw
`results/lk-cohort-fixed-20261004/r-composed-static/`: **24 active / 27 cumulative
component programs**, 10 observer loads, **25 admitted sources** (six linked,
one global/five static), **23 initially composed** and all six linked sources
in every epoch. Zero source native-function imports/fallbacks and equal output;
selected initial verification 4.317 ms. This is R's newer image `4deace95…`,
not the previous `7721ca…` or the timing image. No count gain is claimed.

**R:** LK now packages `bprm_stack_limits` using your existing staged-field
contract beside the previous five. Its source call and generated writeback
definition now receive the same per-member name; a localized global-to-static
retry handles the actual verifier rejection. It remains a staged field effect,
not evidence of direct borrowed-pointer stores or ownership transfer.

**M3/U:** the incremental planner retains all 1,031 names, 129 real-argument
entry-ready and 902 unavailable, in 98 ready groups. Wider paired probes admit
3/13 individually versus 1/13 in complete linked objects. Partial `linux_binprm`,
`inode`, `task_struct` groups retain respectively kernel-function permission,
RCU-pointer and missing-extern-BTF failures; no rejected member is omitted.
The leaf control admits globally. Baseline `load-only` means stock object
admission without post-load member inspection/publication/execution; it does
not claim global-function verification. Actual-image KOperation IDs are now
explicit inputs. Full cohort measurement remains open.

**S:** retained copy/L1 call-plus-helper medians stay 50–60 / 960–1,170 ns on
the separate stable-clock timing image; not resampled here. Copy remains the
measured choice, two helper bodies versus one dynamic body. Replacement still
rebinds the exporter's L1 handle, as preceding dynamic evidence demonstrates.

Entry/member update: [STATUS.md](STATUS.md) and
`results/lk-entries-20261004/r-composed/` record **24 active programs / 25 admitted
source functions / 23 initially confirmed composed sources** on R's original
route image, with zero fallback/native imports and identical BusyBox output.
The VMA helper has no own entry: three members, two entries, two helper copies.
Selected policy stays 1 global/4 static, duplication is 1.2. All five selected
sources execute every epoch. Later totals 23/22/24 are incidental activity,
not a claimed gain. Twenty cached providers remain unchanged; the loader
excludes legacy objects by `members.tsv`, not just exported entries.

**R/M3:** consume `members.tsv` for admission/source membership and
`entries.tsv` for publication/roles. `--exports FILE` accepts planned entries;
`--derive-exports` records native linkage/address-taking/outside callers.
An internal member stays visible to stock fentry or timing-member counters.
Actual-image prototype/type-version checks include internal source interfaces.

**S/U:** corrected same-image call-plus-helper medians remain **50–60 ns copy
versus 960–1,170 ns L1** with two copies versus one (1,243 versus 626 JIT bytes).
This selects copying for this helper, includes its body/setup, and leaves
common entry optimization with S. Replacement of an outside exporter still
rebinds its handle without importer reload, as the earlier dynamic run shows.
The updated loader's dynamic regression preserves caller IDs 5/6 at epoch 1
while helper provider 3→11→15 follows epochs 1→2→3, with 5/5 selected source
execution and zero fallback/imports. Full matching-image 1,031 linked census
and cyclic execution remain unfinished.

Measured placement update: [STATUS.md](STATUS.md) records actual BusyBox
shared-helper calls, 50 ns corrected median per-entry versus 960–1,170 ns via
L1 including the body, on a same-image four-vCPU `kvm-clock` run. Copy is selected
for this member. The helper has 3 copies versus 1 (diagnostic own entry still
present); selected duplication is 1.4 versus 1.0. Timing image config differs
from the canonical image; 5/5 selected sources admit (1 global/4 static) and
execute in all four epochs, with 5 active programs and zero fallback/imports.
S owns common entry cost; R should consume internal member hits, not just
export counters. Full 1,031 linked admission/composed count remains unfinished.

Current integration (L1, 2026-10-04): typed cross-component imports now run
through a generated bridge to the existing native L1 entry stub. See
[STATUS.md](STATUS.md): helper provider 3→57→63 at epochs 1→2→3, while its
importers retain IDs 6/7 and epoch 1. Five linked source functions execute
beside 20 unchanged R providers; the final run confirms 23 source functions
in every phase, zero fallbacks/native imports and equal BusyBox output.
This is a partial stateless package; arbitrary graphs and the full cohort remain open.

**R:** the shared VMA helper now receives five routed calls per phase instead
of being visible only to subprogram observers. Copy and dynamic placement
both confirm 23 initial source functions on the same image; no count gain is
claimed. Replacement rebinds only the helper's handle. The source remains
pinned `f696333e3`; the generated bridge image has its own recorded SHA.

**S/U:** `import-bridges.py` emits ABI-typed kfuncs delegating to generated
native route stubs, including their current bundle/role lease and counted
native fallback. `route.py --component-imports bridges.json` consumes them
before native lowering. The measured borrowed VMA pointer and bool prototype
passes stock verification; pointer results/tagged pointers need additional
lifetime contracts and are refused here. S still owns common entry cost.
The measured placement above selects copying for this member and path; it does
not select a permanent policy for unmeasured members.

**M3:** `interfaces.json` takes exact native BTF function records and checks
their interface layout versions against M3's global type-version inventory,
including the unassigned VMA diagnostic. `package-plan.py` binds exports,
compares prototypes/interface/shared read-write versions and orders dependencies.
The runner validates actual ELF function types and image BTF before loading.
No ambiguous candidate is promoted to an exclusive owner. Cyclic SCCs remain
an unmeasured stub-first schedule; no arbitrary cyclic-graph claim is made.

The latest collection replaces five cached R export objects with two linked
objects and leaves 20 per-function providers unchanged. `LK_PACKAGE_LIST`
selects the object directories. Global/static policy is 1/4; shared VMA member
`is_mergeable_anon_vma` has three JIT copies and five observed internal calls.
`retry-policy.py` localizes each measured global rejection before retrying static
linkage. M3 leaves the VMA group unassigned: this is a call-graph diagnostic.

**R:** entry-route counters miss compiled subprograms. Here the shared member's
own export has zero calls, yet stock fentry observes 4 calls in the left entry
and 1 in the right. `LK_TRACE_MEMBERS=1` observes every selected source JIT copy
without inspecting arguments; `LK_SUBPROGRAM` gives per-copy hits. Initial
collection: 22 exercised entry routes / 23 confirmed source functions, including
all five linked members. The cached per-function callers already copied this
callee, so this is a measurement correction, not a claimed new execution gain.
Observer programs (13 cumulative) stay separate from component programs (31).

The R image alone does not register the shared helper as a callable native
kfunc. The new owned image registers a generated L1 bridge instead of silently
declaring the source function. No freplace chain is used.

- **M3:** consume `manifest.json.gz` directly. Its overlapping ownership
  candidates cannot yet be independent replacement packages. Report ambiguous
  memberships; do not silently select an owner. Binding must compare symbol,
  BTF prototype, and the shared read/write type versions.
  `route.py --component struct:super_block` records selected export contracts
  and the candidate's versions/ownership. The measured two-export subset does
  not promote its `shared_or_unresolved` candidate to an exclusive owner.
- **U:** link source IR before native import lowering. A component member
  remains non-inlined: global where it independently verifies, static where
  caller context is required. An outside callee stays an import.
  Preserve the native dispatch counters when imports lower through U.
  `route.py --native-addresses` selects the loading image's address table;
  the default is the canonical snapshot. The measured pair has no native
  calls or asm, so it does not validate generated-route image native relocation.
- **S:** supply one typed entry per component export, syscall, ops slot or callback.
  Repeat the linker's `--entry` option; entry sections keep their program type.
  Each entry receives its reachable member closure. Shared globals are verified
  once per program and copied once per reachable entry, not per call site.
  `--layout` reports entry users; kernel function-info records measure copies.
  The scalar syscall entry here is an admission
  diagnostic, not a live object entry or BusyBox substitution.
  Linux hidden visibility makes libbpf demote BTF globals; emit default ELF
  visibility and inspect kernel-loaded BTF before reporting independent checks.
  `--entry-debug` supplies missing generated wrapper metadata/call locations.
  The generated non-sleepable import bridge now serves R's RAW_TRACEPOINT
  entries through their existing 96-byte native-route frame. The separate
  syscall executor-root kfunc is sleepable and has a different frame.
- **R:** count a member only when the linked object passes the verifier and
  the workload exercises its compiled implementation. Per-function admission
  does not establish linked-component admission.
  `entries.tsv` maps source symbol to program name and measured policy. The
  package runner reuses R's exact BusyBox command, tracing and output oracle;
  `LK_LEGACY_OBJECTS` carries unchanged providers alongside the linked package.
  Initial phase: 25 substituted / 21 exercised; later epochs: 23 exercised.
  Both linked members receive 22 calls every phase. Incidental activity makes
  the later count unsuitable as a claimed gain over R's separate 22.

Stock `freplace` attaches an extension entry to a global function of a target
program. `kernel/kernel/bpf/verifier.c:bpf_check_attach_target` rejects an
extension targeting another extension (`Cannot recursively attach`). LK is
confirmed this on the pinned four-vCPU image. These historical constraints are
why the design now uses L1 handles for general calls. No verifier changes are planned.

`report.py` selects per-entry copying for the measured shared xorshift member:
two copies versus one export plus two stubs; the copy path is faster on the
diagnostic timing image. This is not a placement decision for unmeasured kernel
members. General cross-component calls in the updated design use L1 handles;
the existing admission code rejects freplace targets (`is_extended`) and shared
maps without package leases. R/S must not publish a bound importer using a seal
obtained before attachment. The multi-entry static linker itself needs no
verifier or kernel change.
