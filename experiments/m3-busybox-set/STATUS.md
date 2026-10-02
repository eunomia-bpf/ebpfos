# M3 BusyBox compiler result (2026-10-02)

- The generic signed 64×64-to-128 multiply comparison rule from `595d8769` is now part of the normal `ebpfos-arena-abi` pipeline. Its arithmetic implementation was checked against 100,343 input triples for each of four signed predicates; this step enables that rule without a separate driver flag.
- Full matching-image set: 1,021 BusyBox-executed functions. Saved control with typed per-CPU imports: 122 BPF objects, 17 stock-verifier admissions. Candidate: **123 BPF objects, 17 admissions** (**+1 compiled, +0 admitted**). LLVM/Clang 18.1.3; kernel image SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
- Only `vruntime_eligible` changes compilation outcome: `bpf_return_abi` to BPF ELF. The stock verifier then rejects the synthetic entry's null `cfs_rq` with `R1 invalid mem access 'scalar'`. `fault_in_kernel_space` changes only its libbpf failure label; its load outcome is unchanged. No compilation or admission losses.
- Both guest batches used real four-vCPU KVM, reached `F_GUEST_END`, and QEMU exited 0. Raw coverage, changed rows, compiler log, ELF, guest logs, and input hashes: `results/m3-wide-default-20261002-evidence/`. Control: `results/m2-busybox-percpu16-20261002/full-local/`.
- This measures synthetic-entry load admission, not live component execution. Arena compat isolation is not verification.
- Next: prioritize the 16-function pipe-write call tree in `experiments/m2-busybox-set/slice.md`, starting with a generic blocker that can clear several of its 15 uncompiled functions.
