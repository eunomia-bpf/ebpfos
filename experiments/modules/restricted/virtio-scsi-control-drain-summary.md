# Virtio-SCSI control drain provider (2026-10-02)

`build_vq_drain.py` compiled unchanged
`drivers/scsi/virtio_scsi.c:virtscsi_ctrl_done` with its saved x86 Kbuild
command. Native DWARF supplied the `virtqueue`, `virtio_device`, `Scsi_Host`,
`virtio_scsi`, queue and command layout. The selected source closure retains
the locked virtqueue drain and conditional `complete()` action. A per-CPU BPF
array holds a private image; no arena or driver-source edit is involved.

The IRQ import filter found zero unresolved imports. On the stock verifier
in a real KVM guest, 16 `BPF_PROG_TEST_RUN` cases passed: 0–3 staged buffers,
completion present or absent, and both retry inputs. One-pass cases returned
intent 1; retry cases returned the explicit fallback value `UINT32_MAX`.
Raw compiler, filter and IR output:
`results/m3-vq-drain-20261002/build/`; guest admission and case output:
`results/m3-vq-drain-20261002/load6/guest.log`. The guest used the shared
Linux 7.1.8 KVM image built with Ubuntu Clang/LLD 18.1.3.

The private image stages at most three buffers. Its mock `get_buf` uses the
callback's existing local `len` slot as a bounded ordinal; actual buffer
length is not consumed by this callback. This demonstrates source compilation
and verifier admission for the one-pass control-completion branch, not live
ownership of a virtqueue. Earlier attempts using a map-resident progress
counter hit the verifier's infinite-loop check, and a retry-capable image
spent excessive time in analysis; raw guest logs are `load3/` and `load4/`.
The next generic effect must drain and deliver consumed buffers under the
native queue lock, handle callback re-enable retries and large batches, and
provide fault fallback after any terminal completion.

Per-target cost so far: zero new kernel effects, zero arch headers, zero
driver-source edits; one reusable drain-intent builder, one target layout
contract, and one reusable guest oracle. No live takeover claim is made.
