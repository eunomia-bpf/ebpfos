# Virtio console config IRQ takeover (2026-10-01)

Unchanged `drivers/char/virtio_console.c:config_intr` compiled as a
non-sleepable program from its saved x86 Kbuild command. The generic owner
binder mapped the direct `virtio_device.priv` path to a private image. Its
multiport condition remains in the 12-instruction BPF program. The IRQ
filter found zero imports and rejected zero; the stock verifier loaded it
in a real KVM guest. `BPF_PROG_TEST_RUN` also returned work intent `1` for
feature bits `0` and valid no-work intent `0` for multiport bit `2`.

An in-Kbuild LLVM pass generated one `virtio_driver.config_changed` route,
one successful-probe registration and one teardown. The existing generic
L1 work service now accepts intent `0` as no scheduling, intent `1` as
scheduling, and invalid results as faults with native fallback. Kernel
service commit: `a2ae27777` on `ebpfos/v7.1.8`.

QMP hotplugged four ports while `/dev/vport0p1` stayed open. Each port
appeared through the separate control queue. The config callback route
(ID 2) saw one hard IRQ per phase; with multiport negotiated, the source
correctly chose no work:

| Phase | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 1 | 0 | 0 | 0 | 0 |
| Executed fault fallback | 2 | 0 | 0 | 1 | 0 |
| Source takeover | 2 | 1 | 1 | 1 | 1 |
| Return to native | 3 | 1 | 1 | 1 | 0 |

The earlier `control_intr` work route also passed the full native, fault,
source and rollback KVM oracle after the service API change. Raw provider
and kernel build: `results/m3-config-provider-20261001/`; source-decision
test: `results/m3-config-cases-20261001/guest.log`; live config guest and
QMP output: `results/m3-config-live-attempt-20261001/`; control regression:
`results/m3-control-regression-20261001/guest.log`.

Per-target cost: **zero new effect kinds**, **zero arch headers**, **zero
driver-source edits**, and a 14-line target contract. The reusable route
pass is 122 lines; the generic service extension was six added kernel
lines. This proves live no-work behavior on a multiport device. The
single-port scheduling branch was tested by `BPF_PROG_TEST_RUN` but has
not yet been taken over through a live host event. No arena was used.
