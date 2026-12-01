# QEMU hot removal failed before the driver lifecycle test

A device-removal test depends on the emulated bus and guest hotplug configuration. Failure to issue a supported removal operation cannot establish a bug in component teardown or code retirement.

## What happened

On 2026-10-02 [6203d706](https://github.com/eunomia-bpf/ebpfos/commit/6203d706) and [the balloon lifecycle record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-balloon-lifecycle-summary.md) preserve four unsuccessful attempts under `results/m3-balloon-lifecycle-20261002/live1/` through `live4/`: Q35's root bus rejected removal, a PCIe root port required guest hotplug support, and forcing native PCIe port services made the balloon inaccessible at boot. Guest sysfs unbind/bind instead executed driver remove/probe. `live5/` records removal of route 1, registration of route 2 and a new native stats callback; QMP's stats timestamp advanced. [The active-teardown follow-up](../history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-balloon-active-teardown-summary.md) also unbound an active historical provider, removed ID 2 and reprobed ID 3 without carrying the provider over; raw `results/m3-balloon-active-teardown-20261002/live-final/`.

## Root cause

The earlier attempts could not provide the requested platform event. Driver unbind is evidence for remove/probe and active-route cleanup, while physical hot removal and platform recovery remain outside these runs.

## Options and trade-offs

Rebuilding guest hotplug support and choosing a compatible bus costs setup effort but tests physical removal. Sysfs unbind/bind cheaply reaches the unchanged driver's lifecycle callbacks; it has narrower platform coverage. Reusing a new object's old route/provider would hide lifetime and identity bugs, so the observed native state after reprobe matters. Neither path changes stock verifier rules or measures dispatch speed. Today's compiled components need correct object/effect retirement; historical native route IDs are retired.

## Decision and rule location

The historical test used sysfs and stated its scope. [Design components and switching](../../docs/design.md) owns lifecycle/quiescence; [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps failed setup attempts separate from executed evidence. No new production hotplug check is required by this record.

## Notice it early

Verify bus support, guest configuration and device presence before loading a provider. Record whether the requested event reached remove/probe, then inspect both old-object disappearance and new-object state.
