# L1 locked scalar section for componentizer lowering

The BPF import `bpf_ebpfos_effect_locked_u64_irqsave(handle, slot, request,
sizeof(*request))` uses the request in
`kernel/include/uapi/linux/ebpfos_locked_section.h`. A component may use one
of eight slots on its routed object handle. Each slot is a zero-initialized
64-bit scalar in the L1 effect object and has a kernel-side raw spin lock.
The call compares `expected`, optionally installs `desired`, and always
returns `observed` on a valid request. Return 0 means commit; 1 means retry;
negative values reject the call. Z may compute a new scalar value outside
the lock and retry, then perform wake, wait, copy and signal effects after
the call. No BPF instruction or sleepable effect runs while L1 holds the
lock; the kernel restores the caller's IRQ state before returning.

This interface is deliberately a scalar transaction, not a general closure
executed under an untracked spin lock. The stock verifier rejected the older
pointer-based `bpf_ebpfos_effect_irq_cmpxchg` when its value was an arena
field: `R3 type=arena expected=fp` at 17 processed instructions in
`results/e1-locked-20261001/arena-probe/guest.log`. The scalar slot avoids
passing an arena pointer to a kfunc. It is L1 effect state keyed by the
object handle, so live takeover still needs an import step to seed the slot
from Linux's count before publication. The componentizer must also prove its
critical section can be lowered to a retrying scalar transaction and place
sleeping and wake effects outside it. This contract does not cover arbitrary
multi-field source critical sections.

Kernel commit `716cc3f15` adds the generic L1 effect and the shared header.
`results/e1-locked-20261001/kvm-probe-final/guest.log` is a real 4-vCPU,
3072 MiB KVM boot on image SHA-256
`a2cb0679343324e4abe2d60b8d1b6b595a173fe965bfea92e9fc922d8ff97eb3`.
The guest identifies itself as `7.1.8-00152-g7c786b7f4d8b-dirty`; the
suffix reflects the concurrently edited shared kernel tree. The L1 service
KUnit suite passes 4/4, including scope mismatch, invalid slot/size, CAS
success and mismatch, and IRQ-state restoration. An admitted sleepable BPF
probe using the exact UAPI request loads with 22 processed instructions.
The KUnit call executes the effect inside the guest; the BPF probe verifies
admission and symbol typing, not a routed eventfd execution.
