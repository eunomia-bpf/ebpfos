# A typed store must preserve the verifier's read-side nonnull facts

On 2026-10-10 the generic typed-store diagnostic rejected scalar 7, incompatible
pointees, wrong-global authority and expired references/RCU pointers, but admitted
NULL into `task_struct.group_leader` (7 processed instructions; never executed).
Stock `BTF_TYPE_SAFE_RCU(struct task_struct)` describes that field as never NULL.
Ordinary BTF pointer syntax did not carry this restriction, so a store check
using only that syntax contradicted the existing read typing. Implementation
stopped and the question returned to the operator. [Matrix and CSVs](../../experiments/u-imports/typed-pointer-stores-20261010.md);
raw `results/u-typed-pointer-stores-20261010.tar.gz` retains the exact verifier log.

Effective pointee/nullability/address-space and lifetime facts must agree across
reads and writes; field permission plus a syntactic pointer type is insufficient.
The same control also exposed diagnostic prerequisites: external LLVM linkage
left the LRU's DWARF `SPFlagLocalToUnit` and static BTF intact; existing
`normalizeDebugLinkage` restored independent global validation. Host compilation
confirmed this pin has no `bpf_reg_state::off` (use `var_off`) and the shared LLVM
plugin requires PIC libbpf objects. The final no-JIT probe's unmatched tar glob
interleaved stderr into base64; filtering base64-only lines recovered the archived
verifier output without rerunning the unsafe case. All failed attempts remain raw.

Archive retirement also caught a member-root mismatch: the validation used
`results/<run>/...` although tar members began at `<run>/...`. The failed lookup
kept raw intact; relative lookup then verified every byte before deletion.
[Retirement extract](../../experiments/u-imports/typed-pointer-stores-retirement-20261010.csv).
