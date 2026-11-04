# Bound public aggregate calls still needed ABI lowering

Restricting aggregate-result inlining to private helpers left an unsupported BPF return ABI at calls to public definitions whose implementation was already fixed. Public visibility and the possibility of substituting another implementation are different compiler facts.

## What happened

On 2026-10-10 [dd62a596](https://github.com/eunomia-bpf/ebpfos/commit/dd62a596) extended the C++ result pass to strong, bound public definitions. In the focused WK recipe, `bpf_mkobj_ops` and `make_bad_inode` changed from small-return backend errors to 174 BPF slots each. Their aggregate exports and source prototypes remained unchanged and unsupported as standalone BPF globals. Inlining `tnum_mul` in `adjust_scalar_min_max_vals` instead exposed a later wide-multiply/aggregate-intrinsic error; that body still failed.

The nested public-helper control matched 4,096 separate native/eBPF KVM pairs, including volatile writes. Its scalar containing global admitted at 38 processed instructions. Host eligibility/effect controls also passed. Evidence: [rule table](../../experiments/v-verifier/WHOLE-IMAGE.md), `results/v-pure-results-20261010.tar.gz`, and the commit's `register_results.h` and tests. Full-image admission gains remained pending WK.

On 2026-10-11 the same LLVM path also handled small bound direct helpers
whose five memory pointers plus scalar inputs exceed the BPF call registers.
Inlining all three real `init_header` calls lets `__register_sysctl_table` and
`insert_header` emit with WK `020934`'s frozen lowering; both baselines fail
at argument-count code generation. The original helper interface, source
write declarations and remaining calls survive. This is scoped compilation,
with Linux admission awaiting WK. The generic aliased-memory control and
host eligibility/effect checks are recorded in the
[analysis and CSVs](../../experiments/v-verifier/MEMORY-CALL-ABI-20261011.md),
raw `results/v-memory-call-abi-20261011/`. The source `noinline` hint does not
make the native six-argument interface callable by BPF; choosing whole-body
inlining changes code size and proof work, never source completion or budgets.

## Root cause

The earlier eligibility rule used local linkage as the only evidence that a call named its definition. A `dso_local`, noninterposable strong definition can also establish binding; a weak or preemptable symbol cannot. The unsupported ABI concerned the retained call, not the mere existence of an unchanged public export.

## Options and trade-offs

Keeping all public calls preserves their ABI but leaves these BPF backend failures. Inlining every public definition is easy and can substitute the wrong implementation for interposable calls. Inlining eligible bound calls keeps the tested source operations and write attribution, at additional code-size, stack and proof-work cost. Changing the export ABI would require a complete caller/callee lowering; deleting the export would break its other uses. The chosen generic C++ rule fits [Design P2/P3/P4 and Compilation](../../docs/design.md), with ordinary stock checks still required. No runtime speedup or general aggregate-export admission was measured.

## Decision and rule location

`component_link/register_results.h` applies the binding test alongside the existing eligibility restrictions. [Design Compilation](../../docs/design.md) owns generic faithful ABI lowering. Standalone aggregate exports and later unsupported operations remain open.

## Notice it early

Test private, bound public, weak, preemptable and escaped definitions separately. Inspect the containing caller and retained export after inlining, preserve volatile effects, and distinguish reaching a later compiler failure from complete emission.

## Related lessons

[BPF call ABI](bpf-call-abi.md), [visible callee boundaries](px2-visible-callee-call-boundary.md), [source write attribution](source-census-authority.md), [extracted global definitions](extracted-global-definition.md).


The [October18 bulk original-prototype selection/CSVs](../../experiments/p-asm-files/live-prototype-bulk-20261018/analysis.md) distinguishes metadata eligibility from actual call ABI:an opaque pointer can retain its original registration while NativeSet and the stock verifier still check each use. Every physical argument is inspected;an earlier opaque pointer must not hide a later aggregate or over-wide argument. Existing `NATIVE_ALIAS` source names remain owned by their ABI adapters,so bulk discovery cannot replace them with a conflicting direct signature. The21 host selection controls cover those cases,expired/ambiguous/missing bodies and repeat selection;registration alone receives no admission credit.

The October22 [RT directory source joins](../../experiments/rt-live/directory-mutation-source-batches-20261022/analysis.md) reproduce aggregate-return code generation after a checked timestamp provider grows. Invoke the existing bound-result inliner after source joining, once logical and physical source prototypes have matched. Its thirteen actual helper inlinings retain full bodies, effects and debug scopes; ordinary joins stay byte-identical. The two host oracles pass2,050 return/state pairs and wrong result layouts refuse. Later timestamp-provider and callback-target stops remain refusals; this repairs ABI lowering without claiming callback admission.
