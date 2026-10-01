# Lane R status

- Stable handles route to independent immutable role bundles; native object
  boundaries use `ebpfos_fops_route_call`, with per-call epoch leases.
- Root-only `EBPFOS_IOC_ROOT_PUBLISH` atomically publishes 1..N admitted roles
  per handle. Quiesce drains old calls before migration; abort resumes the old
  epoch. The userspace runtime drives export/import and compare-and-publish.
- A seal leases every state map actually used by its provider. The FD-array
  ABI permits several maps, and the old `map_fd` form remains for one map.
- Legacy policy activation/status ioctls, handlers, state and UAPI are gone.
  Experiment callers now seal and publish directly.
- Kernel commits `d9e388f0a`, `f0e56412e`, `df1612176` were pushed and
  pinned. Generated import filter fix `77f43346b` is also pinned.
- Real 4-vCPU KVM `make kvm-test`: 5/5 PASS with pinned kernel at
  `results/kvm-test-20261001T135321Z/`; raw build log at
  `results/r-final-20261001/make-kvm-test-pinned.log`.
- The new two-map case rejected missing and duplicate map lists, published a
  provider using both maps, rejected external writes to both, and verified
  provider output and both map values after a call.
- Previous run at `results/kvm-test-20261001T132140Z/` exposed a generated
  import filter that denied unrelated kfuncs; fixed in `77f43346b`.
- Next: E3 may use the multi-map seal and per-handle route API for live objects.
