# Virtio balloon stats route lifecycle (2026-10-02)

The already source-derived, non-sleepable `stats_request` component and
in-Kbuild generated route passed a fifth real KVM phase. After native, fault,
source and rollback phases, the guest unbound `virtio_balloon` through sysfs.
The old restricted-work route ID 1 disappeared. Binding the same live virtio
device again registered ID 2; its native callback handled a new stats
request. QMP `guest-stats.last-update` advanced from 1790905818 to 1790905819
across the rebind. The guest ran Linux `7.1.8-00209-g5062a5178938`, built
with Ubuntu Clang/LLD 18.1.3. Raw guest and QMP logs:
`results/m3-balloon-lifecycle-20261002/live5/`.

The generated route already unregisters on `virtballoon_remove` and
`virtballoon_freeze`; this run directly executed the remove/reprobe path. No
kernel effect, arch header, driver source, or verifier change was needed.
The increment for this step is the lifecycle oracle and QMP witness.

The earlier QMP hot-remove attempts are retained under `live1/` through
`live4/`. Q35's root bus rejected hot removal; a PCIe root port then required
guest hotplug support, and forcing native PCIe port services made the balloon
inaccessible at boot. Guest sysfs unbind/bind exercised the driver callbacks
without those platform dependencies. These failed attempts are not takeover
evidence.
