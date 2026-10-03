# APIC IPI import on the matching BusyBox set

The x86 `__SCT__apic_call_send_IPI(int cpu, int vector)` static call has no
compiled IR body or callable BTF import. The U pass binds that exact machine
operation to the non-sleeping `bpf_ebpfos_effect_send_ipi` kfunc, retaining
both arguments. It also emits the kfunc's BTF debug prototype so libbpf can
resolve the BPF object's external call. The kernel service calls the same APIC
static call; kernel commit `f9c79cbb2` is required.

The BusyBox workload ran and was traced in a real four-vCPU KVM guest. Its
990 ftrace-visible names join exactly to the same Clang/LLVM 18.1.3 LTO IR
used for compilation. Image SHA-256:
`6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`.
Both arms use compiler revision `b9bdc30f`, the same generated form table,
IR, image, and stock verifier; only the candidate U import pass differs.

| 990 executed functions | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Control | 156 | 44 |
| IPI binding | 156 | 45 |
| Change | 0 | +1 |

`native_send_call_func_single_ipi` changed from missing external BTF to a
verifier admission. `native_smp_send_reschedule` changed from missing BTF to
`verifier_pointer_type` in its offline-CPU branch. No compiled or admitted
function was lost. `wakeup_preempt_idle` remained a codegen failure in both
arms; the diagnostic label varied between inline assembly and LLVM error.
Both arms completed two guest batches with `F_GUEST_END` and QEMU exit 0.

Raw trace, coverage and guest logs:
`results/u-busybox-ipi-20261003/{trace-final,control-full,candidate-full}/`.
These admissions are synthetic-entry loads, not live component execution;
arena compat isolation is not verification.
