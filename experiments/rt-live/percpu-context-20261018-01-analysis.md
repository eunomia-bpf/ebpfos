# Per-CPU instruction registrations share the existing component domain

Raw: `results/rt-percpu-context-20261018-01/`.

The preceding scoped runtime replay leaves18 instruction-registration refusals;
11 first stop at per-CPU store or CMPXCHG instructions. Reads and arithmetic
already use ebpfos_non_sleepable_component. Store,CMPXCHG,XADD and memory-XCHG
filters duplicate a raw-tracepoint-only restriction. The generic registration
repair makes these four existing families use that same checked predicate:
non-sleepable component raw tracepoints or component TRACING/BPF_TRACE_REPLACE.
Original syscall handling and neutrality for unrelated shared-hook IDs remain.
Ordinary observers,sleepable programs,other tracing attachments,null programs
and absent component metadata stay refused.

Kernel `2864fceda` changes only cold registration filters. It adds no instruction,
proof,verifier analysis,budget,interpreter,JIT,code cache or ordinary-call work.
Ten controls include the actual common predicate,and four configured kernel
translation units compile. These are host controls only;fresh-image KVM source
admission,linking and rollback are pending. No linked-count or execution gain
is yet claimed. PoCs5/6 remain unaccepted.
[Context controls](percpu-context-20261018-01-data/context-controls.csv),
[configured builds](percpu-context-20261018-01-data/kernel-builds.csv).
