# Extracting a caller left its source global as an extern

Selecting a function and its helpers for an execution control does not necessarily retain the definition of storage they reference. An external declaration preserves a name and type while losing the initializer and loadable source object.

## What happened

C5 also found the converse: an immutable LLVM initializer used by a copy was treated as a separately allocated Linux object. The compiler now folds completely known copy bytes into stores before native storage binding. The source definition must be definitive and immutable; volatile copies, relocations and unknown bytes retain their original operations. Constant source offsets are accumulated with LLVM, and dead address calculations are removed so they cannot keep an unused initializer live. [Configuration and scope](../../experiments/p-compiler/c5/constant-copies-config.json) distinguish the original C KVM fixture from a whole-image gain. Clang also splits large array initializers into packed records holding a nonzero prefix and a zero-filled tail. The storage matcher now recognizes contiguous runs of the original elements, retaining the full extent, stride and pointer checks; padding and partial elements still refuse. [Array configuration](../../experiments/p-compiler/c5/array-segments-config.json). ConstantMerge can also retain an anonymous byte literal beside a named C declaration. The compiler recovers identity from the named declaration, retaining all named type contracts, and omits only plain immutable byte-literal descriptions without annotations or expressions. [Named-declaration configuration](../../experiments/p-compiler/c5/named-alias-config.json) records the independent fixture storage and global-verification scope.

The [October22 retained-unit continuation/CSV](../experiments/p-asm-files/hidden-link-refusals-20261022/analysis.md) preserves existing interfaces by re-extracting compiled LLVM units for their data linkage. Root-only extraction first drops compiler-generated read/scalar helper bodies and exposes unresolved externs. The existing direct-call-closure mode retains those definitions; all 27 root instruction comparisons pass. Fresh source normalization had changed two unrelated interfaces, so those preliminary arms remain diagnostic evidence. Final coverage gains two complete closures without losses; separate KVM runs match 4,096 original Linux memblock cases.

The [October22 source-data linkage report/CSV](../experiments/p-asm-files/source-data-linkage-20261022/analysis.md) finds that function extraction copied one original mutable object into several strong definitions, so component linking correctly refused their collision. Split products now carry the original one-definition binding with LLVM ODR linkage, retain external users and writes, and coalesce only equal mapped initializers and types. Independent strong definitions still refuse. All 34 structurally closed duplicate-state roots advance, gaining 16 complete closures; 4,096 KVM cases compare unchanged Linux do_timer/calc_global_load bodies and all controlled counter bytes against a separate native run. This establishes component-link sharing, not bootstrap initialization or cross-component field ownership. Raw: `results/p-source-data-linkage-20261022/`.

The [bounded-data result replay/CSV](../experiments/p-asm-files/bounded-data-results-20261022/analysis.md) retains an initializer without obtaining its runtime pointer cells: three new scalar-result bodies admitted, but the native oracle found 101 wrong NULL results in the status function. Immutable LLVM tables still reached eBPF map loads through a PHI. Projecting their actual constant pointer cells through guarded GEPs and joins repairs the results; mutable, atomic and volatile loads remain intact. Thirty-six compiler controls and 131,869 separate native/eBPF KVM comparisons pass, including two stack-tracking counters. Native stack-pointer addresses are outside the comparison. Raw failed and corrected cases remain in `results/p-bounded-data-results-20261022/`.

The 2026-10-10 public-result control recorded in [dd62a596](https://github.com/eunomia-bpf/ebpfos/commit/dd62a596) selected containing functions with `llvm-extract` but left `register_effect` as an external declaration. Libbpf rejected the missing BTF extern before any eBPF case ran. Selecting the global definition as well preserved its initializer and volatile accesses; corrected separate KVM runs matched 4,096 native/eBPF pairs. Failed and corrected logs, frozen source and commands are in `results/v-pure-results-20261010.tar.gz`; [rule report](../../experiments/v-verifier/WHOLE-IMAGE.md). These are diagnostic extraction results, not a whole-image gain.

The converse 2026-10-10 setup failure has its own record:
[separate extractions duplicated shared state](separate-extractions-duplicate-state.md).

The earlier 2026-10-01 [1b3698b7 provider-closure repair](https://github.com/eunomia-bpf/ebpfos/commit/1b3698b7) already invalidated an `llvm-extract` trial that omitted referenced global definitions. The [whole compile-in record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/P-COMPILE-IN.md#reachability-preserving-provider-closure) marks those raw trials with `INVALID.txt` and excludes their apparent state reductions. The corrected slices kept imported function roots, internal helpers and referenced constant/writable globals through LLVM GlobalDCE. The 37-object replay still had 30 writable-state stops, two codegen failures and five ELFs; a real four-vCPU KVM retry admitted or executed none. Raw: `results/u-imports-closure-37-20261001/` and `results/u-imports-closure-37-kvm-20261001/guest.log`. Its later guest image had no re-established layout parity with P's earlier IR. This is evidence that omitted state was an extraction error, not evidence of compiled ownership or a component that ran.

The October14 [PTE policy selection/CSV](../experiments/proto/archive/loops/mprotect-policy-loop-selection/analysis.md) repeats lost storage binding during source cloning. Its first preflight copies formal-argument mappings into four versions but omits the existing `vmemmap_base` mapping. Removing the original global then leaves a load without a pointer operand; LLVM verification stops before KVM. Each clone now retains the same global binding, and erasure refuses remaining uses. The final separate native/BPF run matches2,806 originals/5,612 comparisons; no global is replaced by an invented source initializer. Raw `results/proto-mprotect-policy-20261014-preflight/` retains the invalid module construction, `-preflight-02/` the repaired emission and `-02/` the executions. Referenced storage bindings belong to the clone context as well as the selected arguments.

## Root cause

Both records selected callable bodies but omitted referenced storage definitions. Unlike the earlier shared-state visibility bug, this failure occurred at load preparation rather than O2 deleting a now-private source effect.

## Options and trade-offs

Keeping only declarations makes a small object but requires a real external binding, which this separate diagnostic did not provide. Selecting the original definition adds its storage and metadata while retaining the tested initializer and effects. Replacing it with a newly invented map or zero value is easy but changes the oracle's subject. Whole-image extraction must preserve actual shared-object identity rather than duplicate definitions per caller. That requires compiler/linker analysis and fits [Design one typed memory and P4](../../docs/design.md). This repair changes neither stock semantics nor measured product performance.

## Decision and rule location

The control retains the actual global definition. [Design Compilation and Data stays where it is](../../docs/design.md) owns source storage identity; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest setup and execution reporting. General component storage linking remains a separate obligation.

## Notice it early

Inspect definitions, initializers, ELF sections and BTF extern diagnostics before launching differential execution. A source name in extracted IR is insufficient; compare the actual reads and writes on both sides.

## Related lessons

[Shared-state extraction](shared-state-extraction.md), [private storage identity](compiler-private-storage-identity.md), [global-map layout](px2-global-map-layout.md), [public aggregate calls](public-aggregate-call-binding.md).

## CPU source-effect extraction recurrence, 2026-10-11

SC's first five-body extract omitted three per-CPU definitions. All 43 area
writes recovered their source names, but primitive domains without source
initializers correctly stayed unknown. Selecting those actual canonical
definitions with the same five bodies retains complete source effects and
removes 43 false writers; no initializer is synthesized. [Analysis/CSV](../archive/experiments/sc-static-calls/CPU-AREA-SOURCE-20261011.md)
cites both extracts/JSON in `results/sc-cpu-area-source-20261011.tar.gz`.
