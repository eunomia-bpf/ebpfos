# Typed per-CPU decrement, 2026-10-02

The generic x86 machine pass now lowers the exact `decq %gs:$0` inline-asm
form when both memory operands name the same 8-byte-aligned per-CPU global.
It obtains that global's current-CPU BTF pointer through stock helper 154
and emits one 64-bit atomic subtract of one. Other pointers and forms remain
unmapped. The machine form table and pass are the only changes between the
paired arms.

The complete **1,021-function matching-image** set used Clang/LLVM 18.1.3,
image SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and its stock Linux 7.1.8 verifier. Each arm completed two real four-vCPU
KVM batches (`F_GUEST_END` in both logs; QEMU exit 0). Both arms used the same
saved F, P, U, and ABI sources and options; their source snapshots and
coverage are retained below. The control includes the previously committed
preemption-pair rule, so it is 124/17 rather than the prior round's 123/17.

| Arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Control, without per-CPU decrement | 124 | 17 |
| Typed decrement | 125 | 17 |
| **Change from this rule** | **+1** | **0** |

`__d_instantiate` is the only changed row: it moves from x86 preflight failure
to an emitted BPF ELF. The ELF contains `lock *(u64 *)(r0 + 0x0) += r1`
with `r1 = -1`, and libbpf resolves the `nr_dentry_negative` per-CPU BTF
symbol. The verifier then rejects the program before analyzing instructions:
`func_info BTF section doesn't match subprog layout in BPF program`. No
execution or admission is claimed for that function. The other 1,020 rows
have unchanged compiled and admitted outcomes.

Raw paired coverage, source snapshots, object, and guest logs:
`results/m2-busybox-percpu-dec-20261002/{control-paired,full}/`. Disposable
split IR, per-unit logs unrelated to the changed row, and guest initramfs
copies were removed. Synthetic-entry admission is not live execution; arena
compat isolation is not verification.
