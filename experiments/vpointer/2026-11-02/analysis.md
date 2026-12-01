# Pointer provenance: private root ABI projection

## Question and setup

Can extraction preserve the physical parameter ABI of a private native
function after LLVM argument promotion, rather than describing an integer
register as its former source pointer?

The passing Native49/AOT51 cohort has 3,471 pointer_provenance roots. This
focused check selects its first 32 roots sorted by function name, before any
load. It is not an image measurement or an estimate of the remaining 3,439.
The original NUMS join and class distribution remain owned by VERIFY.

The original prepared program.o and lowered inputs had been cleaned. The
Native49 linked-ir.bc remains readable. Its frozen units reader and recorded
per-root lowering commands reconstruct the selected inputs; all 32 original
pointer rejections reproduce through the shared census, pool-binding and AOT
export path. Missing inputs in two initial copy attempts were preparation
failures, with no verifier or native credit.

The final isolated comparison preprocesses the current units reader once and
removes only `normalizePrivateParameters(*copy)` for its before binary. This
before reader matches the earlier reconstruction on 31 inputs; one unrelated
current metadata change in `__alloc_disk_node` is rebuilt and replayed in the
final before arm. Comparing these final before/after readers changes exactly
two extracted debug descriptions. All LLVM function bodies compare equal,
and all 32 final BPF executable sections are byte-identical between arms.
No helper, check, call, function-specific rule or new annotation is inserted.

Both arms use the same Native49 kernel, native object, configuration, v6 BPF
emitter and VERIFY rejection-only diagnostic exporter. Two compiler workers
and a 2048-MiB KVM guest serve this small batch. Exact inputs and raw paths
are in config.json; raw loads include deciding errno and detailed rejection.

## Mechanism

`normalizePrivateParameters` already handles private argument promotion and
retains the logical source ABI separately. Extraction cloned a private root,
exported it, then cleared its private debug flag before this existing repair
could run. Equal arity concealed the error: `__btf_type_int_is_regular` actually
receives i32/i64, but retained a pointer/i64 debug signature. Its baseline
verifier initializes R1 as mem_or_null and rejects a 32-bit shift on it.

Project the cloned root's physical ABI before normalizing its exported debug
linkage. Existing pointer descriptions, contract checks and the ordinary
verifier still decide all memory accesses. The typed-store rule and kernel
are unchanged. This also recovers the real parameter descriptions of
`__bio_clone`; the actual function instructions stay unchanged.

## Results

| Final matched replay, 32 roots | Before | After |
| --- | ---: | ---: |
| pointer_provenance first rejection | 32 | 30 |
| no_diagnostic, errno -91 (EPROTOTYPE) | 0 | 2 |
| verified | 0 | 0 |
| trusted | 32 | 32 |
| native or missing | 0 | 0 |

The two successors are `__btf_type_int_is_regular` and `__bio_clone`.
Their body instruction walks proceed past the former pointer rejection, but
native entry binding returns EPROTOTYPE. The guest kernel explicitly prints
`BPF entry '<name>': compiled callable is incompatible` for each. The
retained verifier rejection field contains only statistics, so the shared
parser honestly records no_diagnostic; this workstream does not relabel it as a
native_call_contract success/failure or change another workstream's classifier.
The 30 remaining roots retain their pointer rejection. results.csv gives
every root's before/after class, errno, instruction and diagnostic.

The original reconstructed baseline guest completes in 9.019 seconds; the
after guest in 7.303 seconds. These are load receipts, not performance claims.
The final current-before export retains the identical cached loads and loads
its changed input through the same driver. No rejected function is executed.

## Validation and limits

The existing focused lazy-unit test passes, including its new promoted-scalar
root control, lazy/eager equality, LLVM validity, unchanged function bodies,
aliases, closures, source contracts and type-graph controls. The new case
retains the logical source ABI and adds no pointer authority. Real KVM loads
and exports complete for all 32 roots in both arms. Raw unit output is
results/vpointer-2026-11-02/unit.log; comparison evidence and scripts are
owned under /workspaces/vpointer-inputs.

This fixes lost physical ABI descriptions, with **zero newly verified
functions** on the fixed image. The next demonstrated blocker for the two
advanced roots is native callable compatibility; a source prototype must not
be weakened to make the fixed native image accept a different physical ABI.
The other 30 pointer failures and the rest of the class remain open. No
whole-image build, tools.eval measure, native transfer, kernel modification
or protected design edit was performed.
