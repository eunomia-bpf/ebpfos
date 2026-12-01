# Export checks missed a stale compiled caller's import ABI

A matching manifest and exporter cannot establish that the actual compiled caller uses their interface. Its import may have a different integer width or pointee layout even while its own exported entry remains unchanged.

## What happened

SCH's [late native checks/CSVs](../archive/experiments/sch-file-link/late-null-20261016/analysis.md)
finds the same ordering problem in nullable pointer obligations: final native
rebinding adds stricter consumers after the original NULL-use pass. Replaying
the existing C++ check pass after the final imports and publication contracts
adds15 explicit checks across20 candidates, preserves every owner table and
links7 more original core.c entries in KVM.192 total bindings restore normally
and after forced workload failure;12 candidates still refuse. Existing type,
trust, lifetime, bounds and write checks remain. The first compiler control
expected unsupported stock unwinding; the retained retry correctly observes
this image's terminal UD2. No source error-path equivalence or timing follows.

On 2026-10-05 [7d4c495a](https://github.com/eunomia-bpf/ebpfos/commit/7d4c495a) reproduced an accepted two-component plan with caller ELF `foo(int)` while manifest/exporter required `foo(long)`. The old export-only check missed that truncation boundary. Binary caller-import checks refused it and a second case changing an imported record from 16 to 24 bytes behind an unchanged scalar entry. Matching contracts passed with one actual caller import and none in the exporter. The full [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md#actual-caller-import-contracts-and-disk-cleanup-2026-10-05) records host contract/order/SCC controls, no new KVM run and no admission or performance claim. Raw: `results/lk-actual-imports-20261005.tar.gz`.

An earlier October 3 failure in [d247957c](https://github.com/eunomia-bpf/ebpfos/commit/d247957c) checked the selected import but missed a second declaration that the same LLVM link operation would also resolve. The [whole S linking report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md) retains a host regression requiring all compiled imports to agree before linking, including that secondary return/argument ABI mismatch and ambiguous providers. Reverse-order transitive providers still resolved, and a noinline callee emitted an ordinary BPF subprogram relocation. Checking only the first requested symbol costs less but permits another stale ABI in the resulting unit. Checking the actual set resolved by linking costs modest compiler graph work and preserves the caller’s true Linux ABI without bytecode repair or stock-rule changes. These host diagnostics were not KVM execution or admission; independent input admissions would still require a new stock load of the combined closure. Notice the omission with two imports resolved by one provider input, changing only the second signature.

## Root cause

The 2026-10-05 [two-register result record](https://github.com/eunomia-bpf/ebpfos/blob/4fb54da9/experiments/s-composed-perf/README.md#two-register-integer-aggregate-results-2026-10-05) supplies an executed stale-caller example in the private runtime API. Adding a fourth context-export parameter broke an existing three-argument diagnostic caller and caused a NULL write in image #96. The old API was restored, publication derived result width from the already-checked immutable BTF result, and diagnostic consumers were rebuilt against matching private headers before image #97 passed. Both failed guests remain in `results/s-two-register-return-20261005.tar.gz`. A new exporter prototype did not update an already-built caller. The final diagnostic supports the tested result shapes; it does not establish general compiled-kernel closure or arbitrary ABI migration.

The report identifies checking planned importer records and actual exports while omitting actual import BTF. Inference: a complete-looking plan concealed an unchecked emitted boundary.

## Options and trade-offs

Manifest-only checks are cheap but cannot detect stale caller objects. Checking actual import prototypes and referenced layouts adds linker work and protects the observed ABI bug without modifying code or verifier semantics. Restoring the existing API and deriving immutable data at publication avoided the observed private-caller break at small implementation effort; changing an interface instead requires rebuilding its actual consumers. ABI-compatible values still need source calling attributes, lifetime, execution-context and write contracts. Imports absent from the compiled subset need no runtime dependency; future lowering must preserve the contracts of the calls it actually emits. This matches today's compiled component linking. Verification time and call cost remain unmeasured by host compatibility checks.

## Decision and rule location

The C++ planner checked actual caller BTF before scheduling. [Design Loading and linking and Types and layouts](../../docs/design.md) own callable compatibility, while [CONTRIBUTING.md](../../CONTRIBUTING.md) requires stock admission and honest execution scope. The historical native/thunk transport is retired; checking the actual compiled boundary remains necessary.

## Notice it early

Keep the caller's public entry unchanged while changing only one imported scalar width or pointee layout. Inspect the actual emitted import, not just the manifest or export record, before binding it.

## RT's compiled publication inputs, 2026-10-12

The [RT direct-call publication](../archive/experiments/rt-component-runtime/direct-analysis.md)
uses the same BTF model to check every emitted external function against one
compiled global definition before libbpf's standard static ELF link. The
counterexample keeps both caller entries and the min import unchanged while
changing only the max import's return width. It refuses before relocation,
as do a reordered pointee layout and duplicate exports. The accepted inputs
then load their complete closures and match 16,384 original Linux calls and
complete state snapshots in separate native/compiled KVM guests. Host
contract refusals and actual admitted execution remain separate evidence;
after-handoff compiled loading is still open.
