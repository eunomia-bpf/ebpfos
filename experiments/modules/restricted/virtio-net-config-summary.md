# Virtio-net config IRQ takeover (2026-10-01)

Unchanged `drivers/net/virtio_net.c:virtnet_config_changed` compiled from
its saved x86 Kbuild command as a non-sleepable BPF program. The generic
direct-device owner binder matched one `virtio_device.priv` path. Native
DWARF located `virtnet_info.config_work` at offset 112. The callback's
`schedule_work` became a work-schedule intent. The IRQ compile-time filter
found zero imports and rejected zero; the stock verifier loaded it in a
real KVM guest.

The same generated device-table route pass used for virtio console and
virtio block found one `virtio_net_driver.config_changed` callback slot,
one successful-probe registration and one teardown in Kbuild. No kernel
change was needed after the generic workqueue effect.

The KVM guest held an `AF_INET` socket open on `eth0` while QMP toggled
the virtio-net link down, up, down and up. `SIOCGIFFLAGS` reported the
expected `IFF_RUNNING` state in every phase. Route 1 counters were:

| Phase | Link | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | Down | 2 | 0 | 0 | 0 | 0 |
| Executed fault fallback | Up | 3 | 0 | 0 | 1 | 0 |
| Source takeover | Down | 3 | 1 | 1 | 1 | 1 |
| Return to native | Up | 4 | 1 | 1 | 1 | 0 |

Raw provider and generated route: `results/m3-virtnet-config-20261001/`;
stock-verifier load: `results/m3-virtnet-config-load-20261001/guest.log`;
live guest and QMP output: `results/m3-vnet-config-live-20261001/`.

Per-target cost: **zero new effect kinds**, **zero arch headers**, **zero
driver-source edits**, and a 14-line target contract. The device-table
route pass and work effect were reused without changes. No arena was used.
