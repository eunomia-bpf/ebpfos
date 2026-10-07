# Virtio balloon stats IRQ takeover (2026-10-02)

The unchanged `drivers/virtio/virtio_balloon.c:stats_request` callback compiled
from x86 Kbuild IR as a non-sleepable raw-tracepoint BPF program. The IRQ
import filter reported zero imports. Its private per-CPU map is a compilation
fixture, not arena isolation. The stock verifier loaded the program in a real
2-vCPU KVM guest running Linux `7.1.8-00209-g5062a5178938`, built with
Ubuntu Clang/LLD 18.1.3.

A generated in-Kbuild route replaced one callback store, registered one
`stats_vq` owner and covered remove and freeze teardown paths. The new
generic restricted PM-work effect holds the native stop lock, applies the
wakeup mask and `pm_stay_awake` under the native wake lock, then queues the
freezable work.
An invalid component result deactivates the route and invokes the native
callback. The route pass also now checks the owner base when matching a field
offset; the existing virtio-console work route still finds its single store
(`results/m3-balloon-stats-20261002/control-route-regression.log`).

QEMU polled guest stats every second. QMP `guest-stats.last-update` advanced
in all four phases. The guest route recorded:

| Phase | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 1 | 0 | 0 | 0 | 0 |
| Fault fallback | 2 | 0 | 0 | 1 | 0 |
| Source takeover | 2 | 1 | 1 | 1 | 1 |
| Return to native | 3 | 1 | 1 | 1 | 0 |

Raw guest and QMP output: `results/m3-balloon-stats-20261002/live-final-clean/`.
The extracted callback, zero-import report, generated route and BPF object are
under `results/m3-balloon-stats-20261002/provider/`; the routed Kbuild object
and final image logs are at the run root as `route-object-final.log` and
`image-final-clean.log`.

Per-target cost: one reusable IRQ PM wake-and-work effect (62 kernel lines,
kernel `2bf293bb9`), zero arch headers, zero driver-source changes, zero
verifier changes and zero BPF imports. The parent adds one generic effect
builder, extends one existing route pass, and adds the layout contract and
live oracle.
