# Lane R status

- The L1 API in `runtime/include/ebpfos_runtime.h` registers stable handles,
  admits 1..N-program packages, drains calls, transfers opaque state with a
  schema hash, publishes an epoch, and aborts failed migration. `ebpfosctl`
  controls the root. `replace_at` / `publish-at` accept any increasing epoch.
- Live calls use kernel per-handle epoch leases and immutable role bundles;
  the userspace registry is a control mirror. Admission leases referenced
  state maps. The pinned kernel's stock verifier checks providers.
- `make kvm-test` passed 10/10 on real 4-vCPU KVM with the field
  writeback route kernel, Ubuntu clang 18.1.3. Raw:
  `results/kvm-test-20261003T232442Z/`.
- Stateful toy oracle: V1 to V2 migration and V3 fault rollback passed with zero mixed or lost calls.
- Direct routing now carries 64-bit scalars and BTF-typed pointer arguments
  through invocation-scoped kfuncs; full-width output and native fallback
  use the existing non-sleepable L1 route and drain. Pinned kernel objects build.
- Unused pointer retrieval is elided; nullable read-only pointers keep source
  null checks. Raw: `results/r-composed-unused-pointer-20261003/five-gpl/`
  and `results/r-null-rw-20261003/`.
- Complete write-only struct and scalar outputs stage BPF stack words and
  commit on success. Four-vCPU run: 12 admitted, 11 exercised, 270 calls,
  identical BusyBox output; scalar output added 4.
  Raw: `results/r-scalar-output-20261003/{one,twelve}/console.log`.
- Source-checked pointer identity results return through a generated kfunc.
  Four-vCPU KVM: 13 admitted, 12 exercised, 1,167 compiled calls, zero
  fallbacks, identical output. Raw:
  `results/r-pointer-identity-20261003/thirteen/console.log`.
- The canonical route image has 93/101 matching BTF signatures. Read-only
  void-pointer refinement moved admission from 20 to 21/101 and live
  exercise from 18 to 19: 398 compiled calls, zero fallbacks, identical
  BusyBox output in four-vCPU KVM. `should_flush_tlb` ran twice.
  Raw: `results/r-void-refinement-20261003/twentyone/console.log`.
- By-value single-integer BTF wrappers add two ABI-eligible names (95 to 97
  on this image). Four-vCPU trials rejected both new providers; existing 24
  admitted and 22 exercised, with native-identical output in the 25-name
  trial. Raw: `results/r-byval-scalar-20261004/`.
- Blocker sequence for this oracle: single-vCPU boot from missing ACPI
  (fixed); missing `.data..ro_after_init` map for `mprotect_folio_pte_batch`;
  nullable RCU `cred` dereference for `in_group_p`. Stop this oracle attempt.
- Route +0/+0; full set 260 compiled / 101 verified (+0/+0); image non-LTO.
