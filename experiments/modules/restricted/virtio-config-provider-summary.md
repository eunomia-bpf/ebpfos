# Virtio console config IRQ provider (2026-10-01)

The generalized owner binder compiled unchanged
`drivers/char/virtio_console.c:config_intr` from its saved x86 Kbuild command.
It matched the single direct `virtio_device.priv` owner path, rather than the
virtqueue path used by `control_intr`. Native DWARF supplied offsets 840 for
`virtio_device.priv`, 824 for its feature bits, 112 for
`ports_device.vdev`, and 48 for `ports_device.config_work`.

The private-image adapter maps the source's `queue_work_on` call to a
work-schedule intent. The source's multiport test remains in the emitted
12-instruction BPF program. LLVM 18.1.3 and the BPF backend emitted a
non-sleepable raw tracepoint program with zero unresolved imports; the IRQ
context filter rejected zero. In a real two-vCPU KVM guest, the stock Linux
verifier loaded it. `BPF_PROG_TEST_RUN` returned intent `1` with feature bits
`0` and intent `0` with multiport bit `2`, both with `error=0`. Raw build:
`results/m3-config-provider-20261001/`; KVM:
`results/m3-config-cases-20261001/guest.log`.

The earlier `control_intr` path rebuilt with the generalized binder and
retained its six-instruction effect intent; raw:
`results/m3-config-regression-20261001/control/`.

This verifies source compilation, context filtering, stock-verifier load,
and both provider decisions. It does not establish a live config IRQ
takeover. The service currently accepts only work intent `1`; accepting a
valid no-work intent `0`, generating a live registration route, finding a
host-driven config IRQ, and testing fault fallback and native return remain.
