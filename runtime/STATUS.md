# Lane R status

- L1 runtime API registers stable handles, admits 1..N-program packages,
  drains calls, migrates opaque state by schema hash, publishes epochs, and
  aborts failed migration. `ebpfosctl` controls the root.
- Kernel per-handle epoch leases and immutable role bundles protect live calls;
  userspace registry mirrors control state. Pinned kernel's stock verifier
  checks providers. No kernel/verifier changes in this step.
- `make kvm-test` last passed 10/10 in real four-vCPU KVM:
  `results/kvm-test-20261003T232442Z/`. Toy V1→V2 migration and V3
  rollback had zero mixed or lost calls.
- Generic BTF stubs carry full-width scalars, typed pointers, two-register
  aggregates, output writeback, and native fallback through L1. Pointer
  identity and source-checked nullable arguments are supported.
- Two-register `timestamp_truncate` added 95 compiled calls in the prior
  25-provider KVM result: `results/r-pair-result-20261004/twentyfive/`.
- The current entry linker inlines source calls needing over five BPF
  registers and uses the actual LLVM return type for narrow booleans.
  Rebuilt `timestamp_truncate` passed a real four-vCPU, 3-GiB KVM run:
  25/25 admitted, 23 exercised, 833 compiled calls, zero fallbacks,
  identical native/compiled BusyBox output, guest exit 0.
  Raw: `results/r-entry-inline-20261004/final25/console.log`.
- Three new-provider admission blockers in order: `avg_vruntime` writes a
  read-only typed pointer; `__zone_watermark_ok` computes an unbounded
  trusted-pointer offset; `pid_child_should_wake` uses an invalid variable
  offset into `signal_struct`. Stop this oracle sequence.
  Raw: `results/r-{avg-vruntime,zone-watermark,pid-child}-20261004/`.
- Measured route participation remains 25/101 admitted, 23 exercised
  (+0/+0 this step). Full standard-driver set remains 260/999 compiled and
  101/999 stock verified (+0/+0); separate lane I set is 276/109.
  Route image is non-LTO with provider IR from earlier LTO image.
- Boolean argument ABI now matches BTF u8 to LLVM i1; other parameter
  mismatches stop linking. Rebuilt two providers passed real four-vCPU KVM:
  25 admitted, 23 exercised, 981 calls, identical output, zero fallbacks.
  Raw: `results/r-bool-arg-20261004/both25/console.log`; route gain +0/+0.
- New blockers: `fault_in_kernel_space` unmapped asm; `exact_lock` untyped
  void pointer; `native_send_call_func_single_ipi` missing static-call BTF.
- Next: derive a generic verifier-safe typed-pointer access contract, then
  retry new providers in a fresh oracle sequence.
