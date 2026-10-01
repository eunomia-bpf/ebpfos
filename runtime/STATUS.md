# Lane R status

- Stable handles route to independent immutable role bundles; native object
  boundaries use `ebpfos_fops_route_call` with per-call epoch leases.
- Root-only `EBPFOS_IOC_ROOT_PUBLISH` atomically publishes 1..N admitted roles
  per handle. Quiesce drains old calls before migration; abort resumes the old
  epoch. Userspace drives export/import and compare-and-publish.
- Admission leases every state map actually used by a provider. Legacy policy
  activation/status ioctls and UAPI are gone.
- Real 4-vCPU KVM `make kvm-test`: 5/5 PASS with admission change
  `75089af99` plus concurrent uncommitted restricted IRQ object at
  `results/kvm-test-20261001T205126Z/`; raw build log at
  `results/r-admission-metadata-20261001/make-kvm-test.log`.
- Seal now ignores inert descriptor flags, code-format/profile declarations
  and reserved metadata; the guest proved this while enforcing both map leases.
- Removed 624 lines of unused legacy graph-publication code and its old
  identity/authority checks; only the live component gate remains.
- Control-only registrations no longer need a userspace diagnostic `call`
  callback. Host check and real 4-vCPU KVM control test pass at
  `results/r-control-20261001/{check.log,kvm/console.log}` (cached guest
  kernel `df16121768f2`; this step changes only userspace code).
- BTF-generated `.struct_ops.link` candidates for `file_operations` and
  `net_device_ops` compile, but both fail guest admission: no registered
  struct_ops value type, direct load `ENOTSUPP`. Raw 4-vCPU KVM probe:
  `results/r-structops-20261001/probe-kvm-2/`.
- `net_device_ops` has 86 BTF members; stock struct_ops supports at most 64.
  Both target types lack subsystem registration/update callbacks.
- KVM median ns/call, direct / L1-native / L1-component: mem `/dev/null`
  write 127 / 190 / 6073; dummy AF_PACKET transmit 506 / 546 / 6767.
  Raw logs: `results/r-structops-20261001/{char-bench,net-bench-3}/guest.log`.
  Dummy timed component phase counted 15,100 component entries, zero Linux.
- Recommendation: keep L1 for mem and dummy. No struct_ops target timing is
  available because neither candidate loads. The component times include
  provider and effect-service work; see `structops-eval/README.md`.
- Next: define an upstream-compatible non-sleepable provider entry for
  IRQ/softirq. Current syscall-type providers are sleepable and the gate can
  wait; do not route interrupt calls through it. Revisit struct_ops only if
  upstream registers these types with live-object lifetime/update support.
