# Admitted faulting reads could return zero

Admission of a typed read does not prove that its fault behavior matches the native source. A recovered zero can make an invalid access appear to work.

## What happened

The original lessons records PTR_TO_BTF_ID loads using the JIT exception table and returning zero on fault. The pinned [execution/core studies](../history/before-end-state/core-design.md) and [user-copy idiom](../history/idioms/user-copies.md) retain machine and recovery obligations. The 2026-10-01 [arena fault probe](../history/toolchain-before-end-state/arena-compat-probes/arena-fault-semantics.md) independently observed zero and discarded stores on an unpopulated arena page; this is a separate pointer class, not universal proof of all faults.

The 2026-10-10 [untrusted BTF fault prototype](../../experiments/proto/archive/native-abi/untrusted-btf-faults/analysis.md)
provides a current stock typed-pointer control: ten native addresses and
1,280 compiled calls in real KVM. `bpf_rdonly_cast` produced
`untrusted_ptr_timespec64()`; a 64-bit field read returned zero both for a
mapped zero and for an unmapped kernel guard or any of seven crossing loads.
`bpf_probe_read_kernel` returned zero plus `-EFAULT` for those faults. The
native type-3 exception load retained its nonzero initialized destination
and fault flag 1. Each matched its measured contract; the three contracts
are not semantically interchangeable. Raw:
`results/px3-untrusted-btf-faults-20261010-02/`. The failed native NULL
control is documented separately in [SMAP before fixup](../../docs/dev/lessons/smap-before-exception-fixup.md).

On 2026-10-10 [0a827ae8](https://github.com/eunomia-bpf/ebpfos/commit/0a827ae8) extended the control to signed/unsigned narrow loads and BPF v3/v4: sixteen admitted components, 6,656 compiled reads including 2,432 actual faults. Signed v4 saved two instructions for mapped sign extension but still returned zero on faults without the native sentinel or flag. [Signed-load analysis and extracts](../../experiments/proto/archive/native-abi/narrow-signed-faults/analysis.md) retain the separate contracts; [the dump-mode lesson](signed-probe-dump-modes.md) covers their representation difference. These are kernel guard/crossing fixtures, not reclamation evidence.

The 2026-10-02 [block fault-boundary record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/null_blk/postentry-fault-summary.md), kernel `0c56cb5d2`, distinguishes missing-before-entry from failure after entry. In clean four-vCPU KVM, faulting `queue_rq` and `submit_bio` diagnostic providers returned `EIO`, recorded one fault and zero native replays; the brd 4 KiB page stayed unchanged. Later requests could use the native driver after route disable. A separate unchanged-source null_blk no-storage run completed 75 component requests. Raw: `results/m3-block-postentry-20261002/{fault-kvm-clean,source-kvm-clean,bops-fault-kvm-clean,bops-native-kvm-clean}/`. Inference: replay after an entered provider may duplicate effects even when the final status is failure. A pre-entry retry and a post-entry error have different source contracts; test both and retain partial writes. Today's native fallback is retired, so the surviving obligation is faithful compiled fault/partial-effect behavior under stock checks, not restoration of the route.

The [RT group-copy fault probe/CSV](../experiments/rt-live/group-copy-fault-views-20261022/analysis.md) finds an admitted group-list loop trapping on NULL before its checked user store can return `EFAULT`. The NULL pass now omits a guard only when all uses of address arithmetic lead to matching-image `arg:address` boundaries or representation operations; loads, stores, escapes and other calls retain kernel-pointer checks. The failed pair and corrected pair preserve partial-prefix stores and invalid-capacity precedence without a verifier change.

## Root cause

Inference: stock memory safety and Linux semantic fidelity were being conflated. The recorded JIT recovery mechanism and the source’s exception/fatal behavior are different contracts.

## Options and trade-offs

Using fault-tolerant reads eases acceptance but can change errors and control flow. Adding runtime fallback does not establish static fidelity. Proving valid accesses or faithfully lowering the source exception path costs provenance and section work; single-instruction KOperations need exact fault semantics. That fits P4, with performance measured on the real compiled source rather than assumed from fewer failures.

## Decision and rule location

[Design P4](../../docs/design.md) requires original observable behavior; [user-copy idiom](../history/idioms/user-copies.md) distinguishes source recovery paths.

## Notice it early

Include inaccessible and partially accessible memory in deciding controls. Compare return values, status and partial writes, not just nonfaulting inputs.

## Related lessons

[exception table types](exception-table-types.md), [arena confinement](../history/lessons/arena-confinement.md), [copy in staging](copy-in-staging.md).

The [changing-credential group-query batch](../experiments/rt-live/group-query-changing-credentials-20261022/analysis.md) initially stops before verification on two checked put_user calls whose complete status/stack tuples meet at an LLVM PHI before extraction. The register binder only inspected direct extracts, so the assembly fallback correctly refused their nonstandard return ABI. Track the exact low-word status leaf through the existing aggregate SSA walk; whole-tuple escape, wide status bits and pointer dereference still refuse, and stack identity keeps its separate proof. The new control fails on the old binder and all 56 write/14 read controls pass after repair; KVM then verifies the combined source and checks ordered partial copies through actual callers. An IR-producer diagnostic invoked without arguments returns 2 and executes no controls; the proper read controls are recorded separately. No verifier or native store semantics change.
