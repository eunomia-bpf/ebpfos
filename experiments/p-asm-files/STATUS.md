# Assembly lane

Current stage: [open BusyBox native boundary](../../docs/native-set.md). No new
lifting or KOperations; landed KOperations remain. P registers WK's generated
frontier in bulk from BTF; SC closes indirect targets; WK measures the callers.

[Image-owned ABI records/CSVs](native-owned-frames-20261015.md): the four-case
class PoC now runs as verified BPF, advanced 4/admitted 4/lost 0 within that PoC;
16,384 BPF/native comparisons and 4,096 checked NULL-field calls match. Five
safety controls reject. Image-typed acquire/release frames preserve pointer
store checks and function-local field authority; no verifier/budget change.
All 80 8250 outside APIs processed: 60 adapters generated/compiled, 14 keep their
semantic contracts on the existing ABI, 6 variadic refusals. Original caller
wiring/physical ABI validation remain; module admission stays WK pending.
SC keeps indirect dispatch and can reuse the checked frame capability.
WK already supplies all module native registrations in its 5,700-ID image.

[BTF record-adapter PoC/CSVs](native-record-adapters-20261015.md): one generator
covers 5,569/5,577 declared targets; 8 variadics retain reasons. Whole generated C
module and size assertions compile. One 16,384-pair KVM family matches. No adapter
is registered/wired yet: class instances removed 0, new admissions 0. Program-local
record carrier rejects image-type identity; checked construction/field contracts,
physical ABI validation and generic extern binding remain. SC gets this constraint
for L1 checked dispatch; no cast or matching relaxation is supplied.

[Native nullable results/CSVs](native-nullable-results-20261015.md): 2 interfaces,
4 call instances, 3 roots: advanced 3, admitted WK pending, lost 0; all 3 newly
compile. One generic KVM family 8,192 pairs/zero differences; 21 controls.
Same 5,639-ID image/definition. The next priority is the operator's whole-class
BTF adapter generator and extern bindings; SC keeps checked indirect dispatch.

[Ignored scalar return ABI/CSVs](discarded-native-result-20261014.md):5 interfaces/
6 BusyBox callers; leading dependencies243 overlapping paths. All six ABI
stops clear, compilation0→1 (`perf_event_exec`),0 losses; admission WK pending.
Generic native/rewritten ABI8,192 KVM pairs match,16 host controls pass; six
source bodies unchanged. Same5,622-ID image/definition, no new entry/KOperation
or verifier change. WK use this compiler with `native-record-abi-20261014.def`;
SC keeps the five later native-address/indirect-call barriers. P retains ABI.

[Build retirement/CSVs](build-retirement-20261014.md):19→2 P build trees.
Ten queued image inputs retain four files each through WK-owned filesystem
links; old paths and queued hashes remain valid. No canonical data copies,
raw deletion, compiler/KVM run or admission change.

[Remaining original native bindings/CSVs](native-binding-bulk-20261014.md):
27 missing original functions register in bulk,44 affected roots; leading
worklist dependency370 overlapping BusyBox paths. KVM5,622 IDs (5,594+1+27),
all return0/all5,622 complete BTF graphs match. New source marking caused21
compilation losses and is withheld; old definition restores44 verdicts,32→32.
No per-entry tests. Complete167-root census distinguishes60 already registered,
44 new-registration roots and63 other cases; resolution/admission WK pending.
WK `.build/p-native-binding-bulk-20261014/image` SHA3d0f16bc679a,
unchanged `native-record-abi-20261014.def`, capture separate. P keeps bindings/ABI;
SC keeps native code values/indirect sets. The split-record rule +2 compilation
gain awaits WK. Completed5,526 run:0 new admissions/0 admission losses,
93 own/78 closures of1,012. Former167:88 unresolved/74 earlier native-address
stops/5 verifier rejections;63 ABI stops remain.

[Split scalar record ABI/CSVs](native-record-abi-20261014.md):1 interface/10 roots,
841 historical overlapping BusyBox paths. Compile3→5 (+2), no losses;
189 original functions/all5,594 prior complete BTF graphs unchanged.
KVM5,595 IDs (5,594+1), both register0; generic16,384 scalar-family pairs
agree.24 host controls; no native entry tests. Admission among1,012 WK pending.
WK `.build/p-native-record-abi-20261014/image-machine` SHA039a293b1d2f,
`native-record-abi-20261014.def`; capture separate. P owns bindings/ABI;
SC keeps indirect sets. Shared cleanup recovery uses the prior complete machine
object in place and unchanged registration implementation; no kernel change.

[Native operations-table diagnostic/CSV](native-ops-census-20261014.md): six
selected callers/41 table instances, physical storage matches but complete
type graphs do not. Broad escaping import withheld; new admissions0, no guest.
Latest WK rank183 overlapping paths for three roots; SC keeps indirect targets,
V caller types. Non-emitted witness extraction is a separate in-progress change.

[Remaining native source frontier/CSVs](native-source-frontier-20261014.md):
all70 unavailable entries examined (129 overlapping BusyBox memberships).
14 original C providers across11 units add10 usable bindings; availability
1420/1480,60 remain.15 caller checks preserve8 compilations, gain/loss0;
admission WK pending. Owned KVM registers1563 IDs;1549 old BTF graphs identical.
WK image `.build/p-native-source-frontier-20261014/image-final`,
`native-source-frontier-20261014.def`. Four live-specialized aliases remain
unavailable. V keeps caller ABI/type work; SC keeps indirect target closure.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.

[Generated caller-codec diagnostic/CSV](native-record-callers-20261015.md): four source calls pass ABI rewriting/LLVM verification/BPF codegen; all four KVM loads reject, new admissions 0 and executed pairs 0. Plain UD2 kfunc import is invalid; bpf_throw also lacks configured unwind support. Standalone experimental tool only; production integration withheld. Allocated frame bridges do not satisfy the operator’s new direct-call boundary requirement. P now audits matching-ABI native targets and per-call cost; SC keeps checked indirect dispatch.

[Direct native ABI/cost CSVs](native-direct-cost-20261015.md): three matching ABI targets, two loaded copies each; all six diagnostic loads execute. Actual JIT has one 5-byte direct CALL to each original symbol, no native adapter or indirection. Paired loop costs including native body: 11.11–11.16 ns sched_clock, 23.64–24.55 ns ktime_get, 29.82–30.46 ns get_random_u64. Boundary-only overhead and in-place shared-framework replay remain pending. One generic post-load readback hook covers every manager-loaded entry; all-group controller compiles. Source admissions 0; no verifier/kernel change. SC keeps checked dispatch.

[Source-varargs forwarding/CSVs](native-source-forwarding-20261015.md): all 203 calls in 31 scheduler functions advance past their forwarding boundary; 24 newly compile, compilation lost 0, admission WK pending. Source bodies and va_list copies inline exactly; calls go directly to original nonvariadic consumers, with no native wrapper. Twelve consumers covered, six new; KVM 5,804 IDs /12 groups all0, and one 16,384-case native ABI differential has zero differences. WK image `.build/p-native-binding-bulk-20261014/scheduler-forwarding/image` SHA014ae4d3a577 and matching committed .def. Common preparer/recipes wired; RT in-place execution and boundary-only cost remain pending. SC owns remaining indirect targets; U the segmented accesses; P/RT the init-lifetime binding.
