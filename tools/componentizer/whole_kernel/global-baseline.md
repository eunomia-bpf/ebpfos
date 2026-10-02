# Whole-kernel LTO function baseline

Pinned kernel gitlink: `596e8f0f57804b7f123a31bcdeb15e7e039ace64`. Upstream `CONFIG_LTO_CLANG_FULL=y`; Clang/LLVM 18.1.3; stock verifier in a real four-vCPU KVM guest. Each load uses the boot image built from the same source/config as the linked LLVM IR and module link units.

Guest image SHA-256: `e2e3e839340ab81d99363dce756c4a55709a1aa9b74a94d8cdd96a71d2a59599`. Config SHA-256: `dc24315eae3d4b338aadab051920287ae4c602edbb661a3b683dd9a20231bff5`. Linked IR SHA-256: `58eaee2b5af0bda5791e96a2fc4f60a46c9c3e0e6b60327b99c0e56a18d3cd6a`. F/P/U/arena pass revision: `24f11eca74b9c51b2484477b1a0705b79113c3b3`.
The generic guest runner's `kernel-head.txt` samples the concurrently changing shared checkout; each batch's `kernel-image.sha256` instead identifies the actual boot image and is checked against the build input.

**Corrected global baseline: 50,585 defined functions; 10,334 compiled to BPF; 3,181 accepted by the guest verifier.**

The original run counted 10,327 compiled and 3,179 admitted. Its preflight
mistook empty inline-asm templates for x86 instructions requiring P lowering.
Recomputing the same saved IR and round-7 table cleared 49 vmlinux closures
and no module functions. The 49 functions were compiled with the original
F/P/U/arena revision and loaded on the original matching image: seven emitted
BPF, two passed the stock verifier, and the guest reached `F_GUEST_END`.
The corrected table replaces just those 49 rows in the original census.
Raw delta: `results/m2-global-empty-asm-20261002/`.

| Link unit | Defined | BPF compiled | Guest verified |
| --- | ---: | ---: | ---: |
| `vmlinux` | 50,286 | 10,112 | 3,167 |
| `fs/configfs/configfs.o` | 77 | 41 | 2 |
| `fs/efivarfs/efivarfs.o` | 46 | 43 | 5 |
| `drivers/block/brd.o` | 8 | 6 | 0 |
| `drivers/block/null_blk/null_blk.o` | 101 | 81 | 2 |
| `drivers/net/dummy.o` | 10 | 9 | 1 |
| `drivers/net/veth.o` | 47 | 38 | 3 |
| `drivers/thermal/intel/x86_pkg_temp_thermal.o` | 10 | 4 | 1 |
| **Total** | **50,585** | **10,334** | **3,181** |

Direct call sites resolved within link units: 179,124. Direct donor call sites: 20,568. Indirect call sites: 13,249. These count call sites, including repeats, rather than distinct symbols.

## First failure patterns

Each function has one first failure. An unmapped P x86 operation in a direct-call closure is counted before BPF emission; it was not submitted to the verifier.
For codegen failures, this table uses the original classifier's keyword
priority across the whole compiler log. In the 399 `bpf_call_abi` rows, nine
have a different earliest compiler diagnostic; see
`experiments/m2-busybox-set/global-call-abi.md`. This does not change the
compiled or verifier-admitted totals.

| Pattern | Functions |
| --- | ---: |
| `unmapped_x86_operation` | 39,017 |
| `verifier_invalid_access` | 3,762 |
| `unresolved_external_btf` | 2,372 |
| `verifier_unknown_opcode` | 924 |
| `bpf_call_abi` | 399 |
| `builtin_memcpy` | 326 |
| `llvm_error` | 219 |
| `backend_select` | 131 |
| `codegen_failed` | 116 |
| `verifier_pointer_type` | 72 |
| `bpf_return_abi` | 39 |
| `verifier_reject` | 12 |
| `verifier_timeout` | 8 |
| `split_invalid_ir` | 3 |
| `libbpf_open_failed` | 3 |
| `unmapped_inline_asm` | 1 |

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

## Optional defined-function ABI trial

A same-revision paired rerun of all 399 original `bpf_call_abi` rows emitted
0 BPF objects in the control and 209 with `--pack-defined-abi`; 136 packed
objects passed the matching-image stock verifier in four-vCPU KVM. The
other 50,186 functions were not rerun under this option, so these gains are
not added to the global totals above. Per-function results and remaining
failure patterns: `experiments/m2-busybox-set/defined-abi-all.md`; raw:
`results/m2-defined-abi-20261002/`.

Original compiler logs, per-function rows/objects and KVM guest logs:
`results/m2-whole-kernel-20261001/`. The corrected 49 rows and their matching
KVM guest log are in `results/m2-global-empty-asm-20261002/`. The two new
admissions are `__crypto_memneq` and `bpf_fentry_test7`; one newly compiled
function reached the 60-second verifier case timeout. Arena-based compat
components provide isolation, not verification. A verifier pass here is load
admission for the synthetic entry, not a live component takeover or execution
proof.
