# Lane R status

- Kernel dispatch uses stable handles, independent immutable role bundles and
  per-call epoch leases; E3's native boundary is `ebpfos_fops_route_call`.
- Root-only `EBPFOS_IOC_ROOT_PUBLISH` publishes 1..N admitted roles atomically.
  The per-handle gate drains calls before migration and reopens on abort.
- Admission uses the stock verifier and an exclusive state-map lease. Policy
  freshness, self-declared provenance, meta publishers, special BTF and
  TEST_RUN refusals, effect ceilings and descriptor budgets no longer gate it.
- Kernel commits `f6dee114c`, `c5e93dbe0`, `3b78781ef` were pushed and
  pinned by parent commits `10d6d47`, `bdeeebb`, `7635138`.
- Clean pinned-kernel 4-vCPU KVM: all `make kvm-test` cases passed at
  `results/kvm-test-20261001T112857Z/`; raw build log at
  `results/r-restriction-cleanup-20261001/make-kvm-test.log`.
- Isolated-output `make kvm-test` also passed all four 4-vCPU cases at
  `results/kvm-test-20261001T120937Z/`; raw build log at
  `results/r-restriction-cleanup-20261001/make-kvm-test-isolated-retry.log`.
  That build included other lanes' kernel commits and an uncommitted E1
  `services.c` change. The pinned clean-kernel run above is the R pin oracle.
- The provider frame oracle passed at
  `results/r-restriction-cleanup-20261001/provider-oracle-fixed/`.
- Host runtime and closure checks passed at
  `results/r-restriction-cleanup-20261001/{runtime-host-check,closure-host-check}.log`.
- Two shared-output rebuilds raced another lane and lost object files; the
  first isolated build hit E1's transient `services.c` compile error. Raw
  failures remain under `results/r-restriction-cleanup-20261001/`.
- Current limit: a provider seal request names one map FD, so its lease covers
  one state map. Legacy policy ioctls remain for active experiment callers but
  have no effect on admission or publication.
- Next: retire optional policy ioctls once their experiment callers migrate;
  widen the lease API if a provider needs more than one state map.
