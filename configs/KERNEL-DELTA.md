# Kernel delta at ef0680eb0

Upstream base: Linux `v7.1.8` (`25c76bea8`). The parent `kernel` gitlink pins
the pushed `ebpfos/v7.1.8` commit `ef0680eb0`, so lanes R and E3 can rebuild
against this revision. A concurrent lane advanced the branch afterward; the
parent gitlink remains the L1-only revision.

## Remaining changes versus upstream

| Paths | L1 reason |
|---|---|
| `init/Kconfig`, `kernel/Makefile`, `kernel/ebpfos/{Kconfig,Makefile,core.c}` | Build and expose the component admission/control entry. No key or certificate build input remains. |
| `include/{linux,uapi}/ebpfos.h`, `kernel/ebpfos/{admission.c,component_graph.c,component_graph.h}` | Typed package descriptors, exclusive state-map leases, all-member admission and rollback, and the immutable component graph. Program and map measurements bind loaded members to a package; the stock verifier still admits each program. |
| `kernel/ebpfos/executor_root.c` | Component call frame, provider entry, binding lifetime, and expected-epoch atomic publication. |
| `include/{linux,uapi}/bpf.h`, `include/linux/{bpf_verifier.h,btf.h}`, `tools/include/uapi/linux/bpf.h`, `kernel/bpf/{btf.c,syscall.c,verifier.c}` | Component program type/context restrictions, admission state, and the generic verifier-checked terminal effect. The upstream complexity limit remains 1M. |
| `kernel/bpf/{arraymap.c,bpf_iter.c,map_iter.c,map_in_map.c}` | Prevent external map writers or references from bypassing exclusive package state-map admission and retirement. |
| `kernel/bpf/{cfg.c,core.c,disasm.c,fixups.c,liveness.c}`, `arch/x86/net/bpf_jit_comp.c`, `kernel/ebpfos/koperation.c` | Preserve verified CFG and liveness semantics across the generic terminal-effect call; emit its x86 terminal effect. No machine-root or bounded-memset operation remains. |
| `tools/testing/selftests/bpf/{prog_tests/verifier_noreturn_kfunc.c,progs/verifier_noreturn_kfunc.c,test_kmods/bpf_testmod.c,test_kmods/bpf_testmod_kfunc.h}` | Upstream-style regression coverage for generic no-return kfunc behavior. |

Removed forward: the 4M verifier cap, loop state-containment/invariant/backedge
widening, caller-stack link tracking, JIT relocation/placement and fault path,
continuation transport/dispatch, generated machine-root and compiler-barrier
KOperations, and the experimental KOperation ioctl. Also removed PKCS7 admission
signatures, the trusted keyring, certificate parser/build objects and the
non-semantic kernel-ABI, ELF-nonzero and provenance-nonzero checks, plus the
unused `EBPFOS_KUNIT_TEST` Kconfig option. No verifier
budget or safety analysis was loosened.

## Verification

- Build: `KERNEL_OUT=.build/kernel-K-substrate scripts/build-kernel-image.sh kernel 8`, raw `results/K-2026-10-01/build-94afd.log`. This built `94afd875d`; `ef0680eb0` only removes an unused Kconfig option.
- Four-vCPU KVM component call: `tests/component-call-execution/run-kvm.sh .build/kernel-K-substrate`, raw `results/K-2026-10-01/component-call-94afd.log`; verifies real provider execution, transactional admission and atomic epoch publication.
- Four-vCPU KVM two-role package: `tests/component-closure-entrypoints/run-dispatch-kvm.sh .build/kernel-K-substrate`, raw `results/K-2026-10-01/component-dispatch-94afd.log`; verifies both routes and retained predecessor on refused replacement.
- Four-vCPU KVM provider probe: `tests/may-goto-loop-bound/run.sh .build/kernel-K-substrate results/K-2026-10-01/provider-94afd tests/component-provider-oracle/probe_component_provider.c`; provider admission is load-only by kernel policy, while the frame twin executes. It does not by itself prove provider execution.
- Host toolchains: GCC 13.3.0, Clang 18.1.3. Guest uses the pinned `v7.1.8`-based kernel verifier and x86 JIT. The guest runs are smoke/oracle evidence, not a formal proof.

The old `tests/component-closure-entrypoints/run-kvm.sh package` path still
imports deleted `target_successor_runtime.py` before boot; raw failure is in
`results/K-2026-10-01/component-package.log`. The independent dispatch KVM
package path above is the retained L1 gate. The old nsecs mode likewise depends
on the deleted successor pipeline and is not a current L1 oracle.
