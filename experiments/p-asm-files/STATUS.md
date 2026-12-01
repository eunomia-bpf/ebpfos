# Assembly workstream

Current stage: [open BusyBox native boundary](../../docs/native-set.md). No new
lifting or KOperations; landed KOperations remain. P registers WK's generated
frontier in bulk from BTF; SC closes indirect targets; WK measures the callers.

[Generated caller-codec diagnostic/CSV](native-record-callers-20261015.md): four source calls pass ABI rewriting/LLVM verification/BPF codegen; all four KVM loads reject, new admissions 0 and executed pairs 0. Plain UD2 kfunc import is invalid; bpf_throw also lacks configured unwind support. Standalone experimental tool only; production integration withheld. Allocated frame bridges do not satisfy the maintainer’s new direct-call boundary requirement. P now audits matching-ABI native targets and per-call cost; SC keeps checked indirect dispatch.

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
Same 5,639-ID image/definition. The next priority is the maintainer's whole-class
BTF adapter generator and extern bindings; SC keeps checked indirect dispatch.

[Stopped RDPMC diagnostics/CSV](rdpmc-20261012.md) are pushed; the unfinished
extension and oracle selection are withdrawn, with zero KVM runs. Raw is
compressed. Fixture-free #23's image is unchanged at
`.build/p-file-user-window-native/image`. Earlier lifting evidence remains in
[assembly batch](BATCH.md) and git history.

[Direct native ABI/cost CSVs](native-direct-cost-20261015.md): three matching ABI targets, two loaded copies each; all six diagnostic loads execute. Actual JIT has one 5-byte direct CALL to each original symbol, no native adapter or indirection. Paired loop costs including native body: 11.11–11.16 ns sched_clock, 23.64–24.55 ns ktime_get, 29.82–30.46 ns get_random_u64. Boundary-only overhead and in-place shared-framework replay remain pending. One generic post-load readback hook covers every manager-loaded entry; all-group controller compiles. Source admissions 0; no verifier/kernel change. SC keeps checked dispatch.

[Source-varargs forwarding/CSVs](native-source-forwarding-20261015.md): all 203 calls in 31 scheduler functions advance past their forwarding boundary; 24 newly compile, compilation lost 0, admission WK pending. Source bodies and va_list copies inline exactly; calls go directly to original nonvariadic consumers, with no native wrapper. Twelve consumers covered, six new; KVM 5,804 IDs /12 groups all0, and one 16,384-case native ABI differential has zero differences. WK image `.build/p-native-binding-bulk-20261014/scheduler-forwarding/image` SHA014ae4d3a577 and matching committed .def. Common preparer/recipes wired; RT in-place execution and boundary-only cost remain pending. SC owns remaining indirect targets; U the segmented accesses; P/RT the init-lifetime binding.

[Complete source-varargs forwarding/CSVs](native-forwarding-complete-20261015.md): additional scheduler20 advanced/19 newly compiled/0 compilation losses; admission WK pending. All75 prepared image witnesses use generic nested/multi-consumer forwarding, with original direct consumers and no native wrapper. Three original APIs registered in bulk; KVM5,807 IDs/13 groups all0. One32,768-case native ABI differential has0 differences, including fixed-formal packing. WK image `.build/p-native-binding-bulk-20261014/multi-forwarding/image` SHA88c947901ce9, matching committed.def. SC keeps `kthread_worker_fn` references and internal unavailable closures; no scheduler body becomes native. In-place execution and isolated boundary-only cost remain pending.

P native checked-provider class: [report/CSVs](native-checked-class-20261015.md). All93 requests processed:84 exports registered,9 prototype refusals; KVM256/256 native/BPF comparisons and7/7 guard predicates. Matching ABI emits an original direct call (38.75ns including int_sqrt); old linear checked path costs727–768us. Source replay advanced149 functions (152 calls/52 addresses), LLVM failures0; original scheduler admissions0; WK5,807-entry integration and SC indexed-guard integration remain pending.

[Indexed native class/CSVs](native-indexed-class-20261015.md): generic --checked-dispatch relinking now carries all three SC guard files and replaces an existing guard member.272/272 full prototypes unchanged;84 exports retained; KVM256 comparisons/7 predicates pass; diagnostic loads2→2/lost0, scheduler admissions0. Checked int_sqrt126.25ns/call, direct38.75–40ns, both including body; caller JIT unchanged except CALL relocations. Class image indexed-dispatch/ready SHAda7d73a02ca5. WK5,807-entry composition and in-place scheduler execution remain pending.

[Original context-switch assembly/CSVs](native-context-assembly-20261015.md): header-only prototype retention registers original __switch_to_asm, extending the current full native image5,807→5,808.14 KVM sets all0;5,807 previous full prototypes unchanged. Source __schedule native calls10→11, advanced1/admitted0/LLVM losses0. The36 reaching roots are source reach only. WK image context-assembly/final SHAc431e6a202d5 and committed compiler/capture definitions are ready for its module batch; no new KOperation, wrapper or per-entry differential.

[Native provider composition/CSVs](native-provider-merge-20261015.md): one C++ merge replays7 retained exports into their original units;483 original bodies/443 initializers preserved, LLVM losses0. Complete source-type graph checks repair4 initial misaccepts; all7 outputs remain identical. One expanded32,768-case KVM native/native family has0 differences;22 refusal controls and4 unchanged original machine functions. No scheduler admission measured; full5,808-entry/checked-dispatch composition remains incomplete. No new wrapper, registration or per-call timing.
