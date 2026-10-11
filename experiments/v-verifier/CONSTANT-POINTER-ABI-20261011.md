# Constant pointer arguments

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Bind immutable global addresses and constant offsets in real callee bodies when direct calls exceed the pointer ABI | WK pending; two scoped caller compilation failures removed, no Linux admission claimed | Separate native/eBPF KVM guests: 8,192 pairs, zero differences |

`alternative_instructions` and `proc_doulongvec_minmax_conv` each bind a source
NULL and an immutable address, leaving four pointer arguments. Coherent
extraction retains shared globals. With unchanged WK `020934` lowering, both
baselines fail code generation and both candidates emit objects. Their real
callees and remaining dependencies are still required; WK measures admission.

The C++ rule preserves the full original interface and remaining source types.
Distinct globals/offsets get distinct bodies. Mutable/external storage,
poison/undef, integer addresses, mutable bindings and musttail remain unchanged.
Copied scalar-use annotations are revalidated; this repairs the existing
NULL-only repeat-preparation failure. Host controls pass.

The generic control configures/observes four cells through its exports and
exercises four bound addresses and aliased outputs. All six output words
match. The stock verifier independently accepts six ordinary exports; four
private helpers are checked in callers. LLVM 18.1.3, stock Linux #108, limits
unchanged; image hashes are in the CSV. The initial syscall-driver attribution
attempt loaded without eBPF execution; checking `constant_first` corrected it.
The final annotation repair leaves the executed prepared IR unchanged.

[Key data](CONSTANT-POINTER-ABI-20261011.csv) and
[all paired observations](CONSTANT-POINTER-ABI-20261011.cases.csv) cite
`results/v-constant-pointer-20261011/`, compressed as the adjacent `.tar.gz`:
build commands/sources, failed and passing host checks, coherent subset inputs,
lowering logs, executed artifacts, both guest logs and raw verifier output.
Canonical IR/BTF/images are referenced in place.

`is_x86_event` remains held for checked field/phase evidence; no pointer/write
contract or per-CPU change is included.
