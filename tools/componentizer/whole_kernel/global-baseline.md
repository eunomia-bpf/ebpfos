# Whole-kernel LTO function baseline

Pinned kernel gitlink: `596e8f0f57804b7f123a31bcdeb15e7e039ace64`. Upstream `CONFIG_LTO_CLANG_FULL=y`; Clang/LLVM 18.1.3; stock verifier in a real four-vCPU KVM guest. Each load uses the boot image built from the same source/config as the linked LLVM IR and module link units.

Guest image SHA-256: `e2e3e839340ab81d99363dce756c4a55709a1aa9b74a94d8cdd96a71d2a59599`. Config SHA-256: `dc24315eae3d4b338aadab051920287ae4c602edbb661a3b683dd9a20231bff5`. Linked IR SHA-256: `58eaee2b5af0bda5791e96a2fc4f60a46c9c3e0e6b60327b99c0e56a18d3cd6a`. F/P/U/arena pass revision: `24f11eca74b9c51b2484477b1a0705b79113c3b3`.
The generic guest runner's `kernel-head.txt` samples the concurrently changing shared checkout; each batch's `kernel-image.sha256` instead identifies the actual boot image and is checked against the build input.

**Global baseline: 50,585 defined functions; 10,327 compiled to BPF; 3,179 accepted by the guest verifier.**

| Link unit | Defined | BPF compiled | Guest verified |
| --- | ---: | ---: | ---: |
| `vmlinux` | 50,286 | 10,105 | 3,165 |
| `fs/configfs/configfs.o` | 77 | 41 | 2 |
| `fs/efivarfs/efivarfs.o` | 46 | 43 | 5 |
| `drivers/block/brd.o` | 8 | 6 | 0 |
| `drivers/block/null_blk/null_blk.o` | 101 | 81 | 2 |
| `drivers/net/dummy.o` | 10 | 9 | 1 |
| `drivers/net/veth.o` | 47 | 38 | 3 |
| `drivers/thermal/intel/x86_pkg_temp_thermal.o` | 10 | 4 | 1 |
| **Total** | **50,585** | **10,327** | **3,179** |

Direct call sites resolved within link units: 179,124. Direct donor call sites: 20,568. Indirect call sites: 13,249. These count call sites, including repeats, rather than distinct symbols.

## First failure patterns

Each function has one first failure. An unmapped P x86 operation in a direct-call closure is counted before BPF emission; it was not submitted to the verifier.

| Pattern | Functions |
| --- | ---: |
| `unmapped_x86_operation` | 39,066 |
| `verifier_invalid_access` | 3,759 |
| `unresolved_external_btf` | 2,371 |
| `verifier_unknown_opcode` | 924 |
| `bpf_call_abi` | 399 |
| `builtin_memcpy` | 285 |
| `llvm_error` | 219 |
| `backend_select` | 131 |
| `codegen_failed` | 116 |
| `verifier_pointer_type` | 72 |
| `bpf_return_abi` | 38 |
| `verifier_reject` | 12 |
| `verifier_timeout` | 7 |
| `split_invalid_ir` | 3 |
| `libbpf_open_failed` | 3 |

## KOperation classes in failed closures

These classes overlap; one function may have several.

| Class | Functions |
| --- | ---: |
| `percpu_access:typed_pointer_proof_needed` | 15,014 |
| `atomic_add64:ready` | 146 |
| `atomic_xchg64:descriptor_needed` | 135 |
| `atomic_add32:ready` | 63 |
| `memory_barrier:memory_order_proof_needed` | 54 |
| `atomic_dec64:descriptor_needed` | 50 |
| `atomic_add32:descriptor_needed` | 38 |
| `current_task:typed_pointer_proof_needed` | 18 |
| `atomic_cmpxchg64:descriptor_needed` | 8 |
| `atomic_inc32:ready` | 4 |
| `atomic_xchg32:descriptor_needed` | 2 |
| `atomic_inc32:descriptor_needed` | 2 |

Raw compiler logs, per-function rows/objects and KVM guest logs: `results/m2-whole-kernel-20261001/`. Arena-based compat components provide isolation, not verification. A verifier pass here is load admission for the synthetic entry, not a live component takeover or execution proof.
