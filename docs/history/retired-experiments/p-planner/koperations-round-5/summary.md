# KOperation whole-tree round 5

The generator now covers the two empty compiler-barrier asm forms with a
compile-order-only KOperation. Its LLVM call retains a side effect and memory
clobber. The eBPF proof and native x86 emit both set the unused return
register to zero. The full hardware fence remains an explicit stop because
its memory-order semantics need a separate proof.

Kernel `dfec4419a` passed a real 4-vCPU KVM run in
`results/p-kop-20261001/round-11-barrier-committed/`: the verifier accepted the
barrier proof, the JIT contained the generated native bytes, and the result
was zero. The prior xadd concurrency probe, 12 atomic family cases, and four
bit cases also passed. The failed first barrier probe at
`results/p-kop-20261001/round-11-barrier/` used the ordinary kfunc call tag;
the corrected probe uses the KOperation call tag. The compiler smoke at
`results/p-kop-20261001/compiler-smoke-round5/` emitted BPF ELF for all 22
ready forms, including two barrier forms.

Whole-tree raw output is
`results/p-kop-20261001/{whole-tree-round-5,whole-tree-round-5-kvm}/`.
**26/139 reach BPF codegen, 0/139 verifier acceptance, 0/139 takeover**;
there is no change from round 4. Eleven of the 26 ELFs contain 18 barrier
KOperation calls. All 26 were tried in KVM; 23 stop at missing external BTF,
one at missing program type, one at unsupported extern section, and one has
no recognized program. The 113 codegen stops remain 53 register constraints,
28 unmapped asm, 26 BPF call ABI, three memcpy builtin, two signed division,
and one return ABI. Raw IR is gzip compressed; ELF objects and logs remain.

Per-CPU/current reads still need a verifier-typed pointer model compatible
with native x86 per-CPU storage. Neither class is lowered as a guessed scalar
or untyped import. Arena compat isolation does not establish verification.
