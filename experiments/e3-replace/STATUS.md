# E3 status (2026-10-01)

- Kernel route repair `7dfec6199`; generated `file_operations` interposition
  `ae5b98dad`; canonical 304-byte provider frame fix `cedc5b87c`, pinned by
  parent `c2b5237`. Build: `results/e3-repair-20261001/canonical-build.log`.
- Real 4-vCPU KVM routed Linux run `results/e3-20261001T084930Z/` passed:
  30,000 ordered BusyBox records, CRC32 `f8225997`, same PID/FD/OFD/inode,
  30,000 counted Linux entries on each pipe end. No eBPF cutover executed.
- Read-only BTF ring probe plus non-consuming `tee` byte snapshot passed a
  quiesced KVM fixture: `results/e3-20261001T080547Z/`. This is not live
  migration. `components/clean/pipe/` now has an in-progress state schema.
- Provider-load oracle blocker sequence (three attempts, distinct blockers):
  1. Effect-backed provider rejected before instruction 1: `eBPFOS provider
     programs cannot call kernel functions`; `results/e3-provider-20261001T084437Z/`.
  2. Clean-state adapter rejected: `eBPFOS component state map must be frozen
     before program load`; `results/e3-provider-20261001T085235Z/`.
  3. Frozen clean-state adapter **loaded on the stock verifier** and printed
     `E3_PROVIDER_LOAD_PASS`, but concurrent kernel printk split that token,
     so the shell oracle exited 1; `results/e3-provider-20261001T085302Z/`.
- Stopped under the lane's three-distinct-blocker rule. Do not add another
  workaround in this run. The clean adapter and diagnostic loader are present
  for review; their final package admission, state transfer, V2 migration,
  V3 rollback, and retired-entry counters remain unexecuted.
