# Virtio block request-drain live takeover (2026-10-02)

The unchanged `drivers/block/virtio_blk.c:virtblk_done` callback compiled
as a non-sleepable BPF program from its x86 Kbuild command and passed the
stock verifier with zero unresolved IRQ imports. Its bounded private-image
load and 8-case guest oracle are recorded in
`virtio-blk-request-drain-provider-summary.md`.

A generated LLVM pass replaced one callback registration store, inserted
registration after three static virtqueue-array stores produced by Kbuild
loop optimization, and inserted three teardown calls. The generic locked
virtqueue drain effect now has a block-request delivery kind: after a buffer
is consumed, it runs the source-derived intent, applies the native
`blk_should_fake_timeout()` decision and `blk_mq_complete_request()` once,
then starts stopped hardware queues once after the drain. On an invalid
intent it finishes the consumed request and routes the remaining queue work
to the original callback. The shared test config compiles the fake-timeout
branch away; enabled fault-injection behavior was not exercised.

One `/dev/vda` fd stayed open in a real 2-vCPU KVM guest with a single
virtio block queue. Each phase used 4 KiB aligned direct writes and reads,
checking every byte. The fault and native-return phases also passed.

| Phase | Observed route state |
| --- | --- |
| Native | Four write/read pairs passed |
| Fault | Four pairs passed; faults 1, active 0, native 17, component 0 |
| Attached native | Four pairs passed; native 25 |
| Source takeover | Sixteen pairs passed; native 25, component 32, hardirq 32, faults 1 |
| Return to native | Four pairs passed; native 33, component 32 |

Raw guest output: `results/m3-vblk-drain-20261002/live2/guest.log`.
Kbuild route report: `results/m3-vblk-drain-20261002/route-build.log`;
provider IR, filter and object: `results/m3-vblk-drain-20261002/provider/`.
The guest reported Linux `7.1.8-00202-g9596e118e876`, Ubuntu
Clang/LLD 18.1.3. The earlier SCSI control route passed the same fault,
eight-source-IRQ and rollback oracle on the combined image; raw output is
`results/m3-vblk-drain-20261002/scsi-regression/guest.log`.

Per-target cost: one block-request delivery kind added to the existing
generic drain effect (53 net kernel lines; kernel `9596e118e`), one reusable
138-line generated route pass, one target layout contract, 151 oracle lines
and 58 runner lines. Zero arch headers, zero driver-source edits, no verifier
change and no arena isolation.
