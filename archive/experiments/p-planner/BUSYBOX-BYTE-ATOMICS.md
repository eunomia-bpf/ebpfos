# Generic byte atomics on the matching BusyBox image, 2026-10-03

The P x86 lowering now sends the existing `atomic_byte_mask` AND/OR forms to the generic L1 byte-atomic services. Its former `atomicrmw i8` output could not be selected by LLVM's BPF backend. An exact locked `xorb` form with a returned sign flag now maps to a new generic L1 service, `bpf_ebpfos_effect_atomic_xor8_sign`. The service performs a sequentially consistent byte XOR and returns the sign bit of the resulting byte. No verifier semantics or limits changed. Kernel commit `515e6c58c` was pushed before the parent gitlink.

A new Clang/LLVM 18.1.3 full-LTO kernel build supplied both the guest image (SHA-256 `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`) and linked IR. A real four-vCPU KVM BusyBox trace on that image recorded 107,108 function entries with zero overruns and drops; 999 unique traced names joined exactly to the linked IR. Raw trace: `results/p-atomicxor8-20261003/trace/`. The compiler/verifier arms used those same 999 functions, image, IR, KOperation BTF IDs, root and ABI passes, and IRQ-pair lowering. Their only compiler-table and P-pass differences are the byte-atomic rules. Raw inputs, per-function coverage, failures and verifier logs: `results/p-atomicxor8-20261003/full/`. Each of the six KVM guest batches reached `F_GUEST_END` with QEMU exit code 0.

| Arm | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Control | 226 / 999 | 78 / 999 |
| Candidate | 237 / 999 | 78 / 999 |

Eleven functions moved past BPF backend selection. Six then stopped at unresolved external BTF, four at verifier pointer types, and one at verifier invalid access; no admission was lost or gained. The XOR8 form cleared `unlock_page`'s x86 preflight, but its closure still fails BPF codegen at an indirect call in `__wake_up_common`. The pipe-write slice remains 4/16 compiled and 3/16 admitted in both arms. These are standalone synthetic-entry load probes, not execution of copied functions in the BusyBox path; arena compat isolation is not verification.
