# Repository Rules

- eBPFOS is not a collection of `xxx_ext` policy hooks. Its target is a common
  component model that can replace the implementations behind every OS object
  while unmodified applications continue to run.
- The stable object identity and its application-visible abstract state outlive
  any implementation. A replacement must preserve abstract state, not amplify
  authority, and linearize every in-flight operation entirely in one epoch.
- `make kvm-test` is the canonical executable gate. Host compilation, mocks,
  QEMU TCG, and successful attachment without a real operation are diagnostics,
  not completion evidence.
- Kernel sources live in the `kernel` submodule and are pinned to
  `eunomia-bpf/ebpfos-linux`. Do not regenerate a patched kernel during normal
  builds.
- Preserve raw KVM output under `results/`. Missing tools, unavailable KVM,
  verifier failures, guest failures, timeouts, and absent oracles are hard
  failures.
- Claims measure application continuity, state correctness, authority, and the
  covered workload's remaining calls into retired Linux implementations. Hook
  count and source coverage alone are not system replacement evidence.
