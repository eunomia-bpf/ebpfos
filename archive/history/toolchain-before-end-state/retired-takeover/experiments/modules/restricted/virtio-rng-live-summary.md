# Virtio RNG live takeover (2026-10-01)

Unchanged `drivers/char/hw_random/virtio-rng.c:random_recv_done` compiled
through its x86 Kbuild command. A generated LLVM pass bound its native
`vq->vdev->priv` owner path to a private image; another pass replaced one
callback registration store and inserted one queue registration plus two
teardown calls. The component is a non-sleepable raw tracepoint BPF program;
the IRQ context filter found zero unresolved imports. The generic kernel
effect consumes one queue buffer, publishes its length with release ordering,
and completes the waiter. A fault after consuming a buffer applies that
terminal effect once before returning to native handling.

One `/dev/hwrng` fd stayed open in a real 2-vCPU KVM guest. Each phase read
four 256-byte blocks and printed a checksum of the random data; checksum
values are not compared across phases.

| Phase | Observed route state |
| --- | --- |
| Native | Reads passed; route ID 1 selected |
| Executed fault | `faults=1`, `active=0`, `native=34`, `component=0`; reads passed |
| Source takeover | `native=50` held fixed, `component=16`, `hardirq=16`, `faults=1`; reads passed |
| Return to native | `native=66`, `component=16`; reads passed |

Raw guest output: `results/m3-vq-rng-live-20261001/guest.log`. The in-Kbuild
route report is in `image-build.log`; `image-retry.log` records the successful
image link. The first link hit a full `/workspaces` volume and failed with an
LLD bus error; moving this workstream's isolated build output to `/tmp` provided
space for the successful retry. Guest kernel:
`7.1.8-00186-gc09889e943fb-dirty`, built with Ubuntu Clang/LLD 18.1.3.
Libbpf reported optional BTF metadata rejection (`-EINVAL`, `No type found`)
but the stock verifier loaded the source program and the live route executed.

Per-target cost: one reusable consume-and-complete L1 effect service (kernel
`3bbe369d3`, linked by `793fe1a8d`), one reusable owner-binding pass, one
reusable registration/teardown route pass, and one target contract. Zero arch
headers, zero driver source edits, and no verifier change.
