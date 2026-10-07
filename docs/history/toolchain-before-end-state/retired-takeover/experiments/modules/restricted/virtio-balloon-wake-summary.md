# Virtio balloon IRQ wake takeover (2026-10-02)

The unchanged `drivers/virtio/virtio_balloon.c:balloon_ack` callback compiled
from its saved x86 Kbuild command as a non-sleepable raw-tracepoint BPF
program. The IRQ import filter reported zero unresolved imports. Its private
per-CPU map image is a compilation fixture, not arena isolation. The stock
verifier loaded the program in a real 2-vCPU KVM guest running Linux
`7.1.8-00205-ge13712743a02`, built with Ubuntu Clang/LLD 18.1.3.

The generated in-Kbuild route found three callback stores, two successful
probe paths and one teardown path. It registered the live virtio device by
generic route ID, then delivered normal `wake_up()` semantics through a new
L1 IRQ wake effect. The existing fd route retains its ioctl request size;
ID routes use the request's previously reserved 32-bit field when `fd=-1`.
An invalid BPF result deactivates the route and calls the unchanged native
callback. The effect checks the program pointer before dispatch.

QMP changed a live balloon between 1920 and 2048 MiB in four phases. The
host waited until `query-balloon` reported each exact requested size.
The guest route recorded:

| Phase | Native | Component | Hard IRQ | Faults | Active |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 23 | 0 | 0 | 0 | 0 |
| Fault fallback | 30 | 0 | 0 | 1 | 0 |
| Source takeover | 33 | 5 | 5 | 1 | 1 |
| Return to native | 35 | 5 | 5 | 1 | 0 |

The source-phase oracle also checked that native entries did not change
during the active interval; the preceding native increase occurred before
switching on the source. Raw guest and QMP output:
`results/m3-balloon-20261002/live-committed/`. Route, import and BPF build
output is under `results/m3-balloon-20261002/provider2/`, with Kbuild output
in `route-object.log` and `image-committed.log`. A first guest attempt
failed before verifier load because the generated BPF object lacked BTF
map types (`live1/`); compiling its private image with debug metadata fixed
that observed failure.

The existing fd-selected IRQ routes were rebuilt on the same kernel commit.
The virtio console output and HPET hard IRQ oracles both passed in KVM:
`results/m3-balloon-20261002/fd-route-regression2/guest.log`. An earlier
regression run saw one HPET component tick during the periodic-mode
transition (`fd-route-regression/`). Its oracle now samples the mode baseline
after that transition and still requires native-only nonperiodic work.

Per-target cost: one generic normal wake kind and route-ID addressing in the
existing IRQ service (183 net kernel lines, kernel `e13712743`), zero arch
headers, zero driver-source edits, and zero verifier changes. The parent
adds one reusable source builder, one generated route pass, a target layout
contract, a guest oracle and QMP workload support.
