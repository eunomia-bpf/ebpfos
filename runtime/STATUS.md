# Lane R status

- Stable handles route to independent immutable role bundles. Native object
  boundaries use per-call kernel epoch leases, not the userspace mirror.
- Root-only direct publication atomically swaps 1..N admitted roles per handle.
  Quiesce drains old calls before migration; abort resumes the old epoch.
- Admission leases every state map actually used by a provider. The verifier
  uses the stock pinned kernel semantics; legacy policy ioctls are gone.
- The generic IRQ entry uses a per-handle try-lease and holds RCU until exit.
  A 4-vCPU KVM hrtimer saw V1, `-EAGAIN` while quiesced, V2 after publish,
  and V2 after a faulting V3 import. Its continuous run delivered all 395
  generated events after 65 gated retries, with no mixed epochs.
- Real 4-vCPU `make kvm-test`: 7/7 PASS at
  `results/kvm-test-20261001T234515Z/`; build log at
  `results/r-stateless-control-final-20261001/make-kvm-test.log`.
- The last built pinned image also ran the seven guests 7/7 after the loader
  relocation change: `results/r-relocation-options-20261001/guest/`.
- Call, noop, replacement and two-role packages use minimal typed descriptors
  and direct publication. Closure and ELF host checks pass at
  `results/r-relocation-options-20261001/`.
- Deleted unused package/JSON/continuation identity tooling and its old
  closure fixtures; `make component-closure-entrypoints-check` still passes.
- Removed the unused ELF artifact digest/manifest/policy callback path while
  keeping image measurements as optional loader diagnostics;
  `make elf-program-set-check` passes.
- The ELF loader accepts shared map/kfunc declaration lists with unused
  entries, including more than 64 kfunc names; unresolved relocations still
  fail. Active map seeds are state data, not manifests.
- Stateless contracts omit state hooks and schema; failed partial exports are
  released before rollback. The runtime-control KVM test exercises both.
- BTF-generated struct_ops candidates for `file_operations` and
  `net_device_ops` do not load (`ENOTSUPP`); L1 remains the recommended route.
  KVM comparison is in `runtime/structops-eval/README.md`.
- Next: audit remaining active control-plane code for obsolete signed-admission
  assumptions without changing verifier behavior.
