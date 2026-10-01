# Lane R status

- Stable handles route to independent immutable role bundles; native object
  boundaries use `ebpfos_fops_route_call` with per-call epoch leases.
- Root-only `EBPFOS_IOC_ROOT_PUBLISH` atomically publishes 1..N admitted roles
  per handle. Quiesce drains old calls before migration; abort resumes the old
  epoch. Userspace drives export/import and compare-and-publish.
- Admission leases every state map actually used by a provider. Legacy policy
  activation/status ioctls and UAPI are gone.
- Real 4-vCPU KVM `make kvm-test`: 6/6 PASS at
  `results/kvm-test-20261001T223342Z/`; raw build log at
  `results/r-replace-no-digest-20261001/full/make-kvm-test.log`.
- The stateful replace oracle no longer recomputes inert state/content hashes;
  seal ignores self-declared metadata while enforcing actual map leases.
- Removed unused graph/admission transaction helpers, identity snapshot and
  duplicated binding metadata; root stage/consume/burn remains.
- The IRQ call entry uses the per-handle try-lease and holds RCU until exit;
  a guest hrtimer called it in hard IRQ and observed epoch 1, status 8.
- The same guest returned `-EAGAIN` during quiesce, resumed epoch 1,
  published V2 while quiesced, and retained V2 after a V3 import fault.
- Live IRQ loop: 395 events generated/delivered, 65 gated retries,
  epoch1=60, epoch2=335, zero failures in raw guest console above.
- A raw-tracepoint component can load, seal and publish with a read-only
  96-byte IRQ frame; the guest rejected a context write and wrong ABI ID.
- Control-only registrations no longer need a userspace diagnostic `call`
  callback. Host check and real 4-vCPU KVM control test pass at
  `results/r-control-20261001/{check.log,kvm/console.log}` (cached guest
  kernel `df16121768f2`; this step changes only userspace code).
- BTF-generated `.struct_ops.link` candidates for `file_operations` and
  `net_device_ops` compile but fail guest admission (`ENOTSUPP`): neither is
  registered; `net_device_ops` also exceeds the 64-member limit (86).
  Raw KVM probe: `results/r-structops-20261001/probe-kvm-2/`.
- KVM median ns/call, direct / L1-native / L1-component: mem `/dev/null`
  write 127 / 190 / 6073; dummy AF_PACKET transmit 506 / 546 / 6767.
  Raw logs: `results/r-structops-20261001/{char-bench,net-bench-3}/guest.log`.
- Recommendation: keep L1 for mem and dummy. No struct_ops target timing is
  available because neither candidate loads. The component times include
  provider and effect-service work; see `structops-eval/README.md`.
- Next: remove the unused policy/image digest fields from active package
  generation; a live IRQ boundary still needs a contract-specific retry policy.
