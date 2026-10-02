# Lane R status

- Stable handles route to independent immutable role bundles. Native object
  boundaries use per-call kernel epoch leases, not the userspace mirror.
- Root-only direct publication atomically swaps 1..N admitted roles per handle.
  Quiesce drains old calls; abort resumes the old epoch. The root gate accepts
  empty epoch 0 (`f22125085`); native handoff also needs its object route gate.
- Admission leases every state map actually used by a provider. The verifier
  uses the stock pinned kernel semantics; legacy policy ioctls are gone.
- The generic IRQ entry uses a per-handle try-lease and holds RCU until exit.
  A 4-vCPU KVM hrtimer saw V1, `-EAGAIN` while quiesced, V2 after publish,
  and V2 after a faulting V3 import. Its continuous run delivered all 395
  generated events after 65 gated retries, with no mixed epochs.
- Real 4-vCPU `make kvm-test`: 7/7 PASS at
  `results/kvm-test-20261002T023912Z/`; build log at
  `results/r-initial-gate-kvm-test.log`.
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
- Obsolete descriptor metadata remains reserved wire space; format and typed
  call fields retain their offsets (`6b23aa414`, `f3f3ef546`).
- Resume callback errors now surface; a committed publication still updates
  the registry epoch. The control KVM test simulates a failed resume.
- Publication ignores reserved fields and unused role slots; bounded role
  count and distinct live role IDs still govern dispatch (`1146ea1de`).
- Role 0 and method 0 route in the two-role KVM test; only handles require a
  nonzero value for the control gate's empty-session sentinel (`e1aa1a7e1`).
- Live `/dev/null`, `/dev/zero` and `/dev/full` handoff quiesces native and
  empty root gates before publish/switch; 4-vCPU KVM pass at
  `results/r-two-gate-native-20261002/` (sequential live-FD calls).
- Next: stress an in-flight native call and fault rollback at first handoff.
