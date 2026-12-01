# Exact `mfence` lowering, 2026-10-03

The matching BusyBox image and trace in `results/u-busybox-ipi-20261003/trace-final/` have SHA-256 `6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`. The latest complete same-image census, `results/p-identity-20261003/full/coverage.tsv`, has **156/990 BPF compilations and 54/990 stock-verifier admissions**.

The generator now maps only the exact side-effecting `mfence` form (`void ()`, memory clobber) to the existing `bpf_ebpfos_effect_mb` KOperation. The pinned x86 kernel defines `mb()` as an alternative between `mfence` and a locked add, and the effect service calls `smp_mb()`. The existing x86 lowering pass turns the matched form into that effect call. A Clang 18 source probe emitted the exact form; the pass reported `changed=1 unmapped=0`, and `llc -mtriple=bpf -mcpu=v3` emitted an ELF with the expected effect import.

On the saved matching-image form inventory, the candidate table changes one form row. Eight executed functions in the `mmap` closure each have one fewer unmapped form, but all eight retain at least 76 other unmapped forms. The x86-preflight blocked count remains **726/990**; none becomes newly compilable. **Compiled delta: +0; verified delta: +0** against the cited complete census. No new guest load or execution is claimed. Raw comparison and the small probe were disposable `/tmp/m2-mfence-*` files; the retained full census and KVM logs are under `results/p-identity-20261003/full/`.

Next: a typed per-CPU byte-atomic or IRQ-state operation would clear a single-form closure; those require native semantics that this workstream cannot add to the pinned kernel.
