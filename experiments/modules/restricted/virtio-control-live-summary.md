# Virtio console control IRQ takeover (2026-10-01)

Unchanged `drivers/char/virtio_console.c:control_intr` compiled as a
non-sleepable BPF program from its saved Kbuild command. Its only terminal
effect is `queue_work_on` for `ports_device.control_work`; the generic
private-image adapter records a work-schedule intent. The IRQ compile-time
filter found zero imports and zero rejections. LLVM 18.1.3 reduced this
unconditional callback to six BPF instructions; the stock Linux verifier
loaded it in a real KVM guest. No verifier semantics or limits changed.

An in-Kbuild LLVM pass generated one callback store route, one live
control-queue registration, and one teardown route from native DWARF
offsets. The generic L1 work effect schedules the owner's `work_struct`
on a valid intent and calls the original callback on an invalid result.
Kernel service commit: `9712c1a00` on `ebpfos/v7.1.8`.

QMP hotplugged four virtio-serial ports while the guest held
`/dev/vport0p1` open. Each new `/dev/vport0pN` appeared, showing that
control work ran. The live route counters were:

| Phase | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 5 | 0 | 0 | 0 | 0 |
| Executed fault fallback | 7 | 0 | 0 | 1 | 0 |
| Source takeover | 7 | 2 | 2 | 1 | 1 |
| Return to native | 9 | 2 | 2 | 1 | 0 |

Raw provider and kernel build: `results/m3-vq-control-20261001/`;
stock-verifier load: `results/m3-vq-control-load-20261001b/guest.log`;
live guest and host QMP output: `results/m3-vq-control-live-20261001/`.

Per-target cost: **one new reusable L1 effect kind**, **zero arch headers**,
**zero edits to driver source**, and a 13-line target contract. Reusable
implementation is 266 kernel lines, 134 route-pass lines and 125 builder
lines; the KVM oracle and harness add 242 test lines. The verifier-strict
provider uses no arena; the earlier arena isolation result is unrelated to
this verifier claim.
