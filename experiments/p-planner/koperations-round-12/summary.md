# KOperation whole-tree round 12

The semantic table adds one descriptor-backed 32-bit memory-load asm form,
`movl $1,$0` with a memory input and output register. The original inventory
contains two sites in 47 candidate classes; one previously blocked entry
closure reaches codegen. The proof is an ordinary `BPF_LDX_MEM(BPF_W)` from
the input pointer, so the stock verifier checks the same access bounds. Its
bound x86 emit is `mov (%rdi),%eax`, which zero-extends the result. The LLVM
pass keeps the source asm's side effect and memory clobber. This is a generic
operation on a typed pointer; it grants no access to arbitrary kernel memory.

Kernel `e71fd968b` was pushed before the parent gitlink. The real 4-vCPU KVM
run `results/p-kop-20261001/round-18-load32-bounds/` loaded and executed four
initialized stack cases (0, 1, `0x89abcdef`, `0xffffffff`). Each was accepted
by the verifier, contained the native bytes exactly once in its JIT image,
and returned the expected value. A read at stack offset −516 was rejected
with `invalid read from stack R1 off=-516 size=4`. The image SHA-256 was
`bad2b229fdec3061f22137bf7583bf5cc411f48d2efe281732705bc434252639`.
The image was built from a concurrently changing shared checkout and reported
itself as `7.1.8-00182-g7211977ebc0a-dirty`; this is not a clean-source
reproducibility claim. An earlier probe at `round-18-load32-direct/` wrongly
expected uninitialized stack access to fail; this privileged guest has
`CAP_PERFMON`, for which the upstream verifier permits uninitialized stack
reads. The raw failed run is retained.

Clang/LLVM 18.1.3 emitted BPF ELF for all **32 ready forms** in
`results/p-kop-20261001/compiler-smoke-round12/`. On the fixed 139-candidate
set, **29/139 reach BPF codegen, 0/139 verifier, 0/139 takeover**: one gain,
`fs/debugfs/file.c:debugfs_regset32_fops`, and no loss. All 29 ELFs were
attempted in the real 4-vCPU guest at
`results/p-kop-20261001/whole-tree-round-12-kvm/`. The new ELF stops before
the verifier because libbpf cannot find external BTF for `single_open`.
Guest stops are 26 missing external BTF, one missing program type, one
unsupported extern section, and one object with no program. The remaining
codegen first stops are 53 register constraints, 27 unmapped asm, 26 call
ABI, three unsupported memcpy builtins and one return ABI. Arena compat
isolation is not verification.

A read-only preflight on M2's archived 50,585-function whole-LTO inventory
reduces strict-table stops from 22,904 to 22,871 direct functions and from
39,657 to 39,647 affected direct-call closures relative to round 11. This
is classification on the old image, not codegen or verifier evidence. Raw:
`results/p-kop-20261001/global-load32-preflight/`.
