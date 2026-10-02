# Lane R status

- Stable handles route to independent immutable role bundles. Native object
  boundaries use per-call kernel epoch leases, not the userspace mirror.
- Root-only direct publication atomically swaps 1..N admitted roles per handle.
  Quiesce drains old calls before migration; abort resumes the old epoch.
- Read-only admission info ioctls ignore caller bytes in output fields;
  nonzero-buffer call and noop guests pass (`d378ff4b2`).
- Admission leases every state map actually used by a provider. The verifier
  uses the stock pinned kernel semantics; legacy policy ioctls are gone.
- The generic IRQ entry uses a per-handle try-lease and holds RCU until exit.
  A 4-vCPU KVM hrtimer saw V1, `-EAGAIN` while quiesced, V2 after publish,
  and V2 after a faulting V3 import. Its continuous run delivered all 395
  generated events after 65 gated retries, with no mixed epochs.
- Real 4-vCPU `make kvm-test`: 7/7 PASS at
  `results/kvm-test-20261002T022754Z/`; build log at
  `results/r-zero-route-20261002/make-kvm-test.log`.
- The ELF loader accepts shared map/kfunc declaration lists with unused
  entries, including more than 64 kfunc names; unresolved relocations still
  fail. Active map seeds are state data, not manifests.
- Stateless contracts omit state hooks and schema; failed partial exports are
  released before rollback. The runtime-control KVM test exercises both.
- BTF-generated struct_ops candidates for `file_operations` and
  `net_device_ops` do not load (`ENOTSUPP`); L1 remains the recommended route.
  KVM comparison is in `runtime/structops-eval/README.md`.
- Minimal typed descriptor serialization is shared by call tests, M2/M3
  providers and componentizer packages. Effect IDs/names come from ELF imports
  and matching kernel BTF; host checks cover char, net, null block and seal at
  `results/r-package-descriptor-20261002/`.
- Legacy descriptor identity/resource/budget fields are reserved wire bytes;
  format and typed call fields retain their offsets (`6b23aa414`).
- Unused descriptor flag, code-format and profile declarations are reserved;
  E1's producer and the L1 multimap fixture use the typed fields (`f3f3ef546`).
- Resume callback errors now surface; a committed publication still updates
  the registry epoch. The control KVM test simulates a failed resume.
- Publication ignores reserved fields and unused role slots; bounded role
  count and distinct live role IDs still govern dispatch (`1146ea1de`).
- Role 0 and method 0 route in the two-role KVM test; only handles require a
  nonzero value for the control gate's empty-session sentinel (`e1aa1a7e1`).
- Outcome: the L1 restriction oracle passes; no admission limit is pending.
