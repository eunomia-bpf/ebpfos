# Virtio-SCSI control drain takeover (2026-10-02)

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
length is not consumed by this callback. Earlier attempts using a map
progress counter hit the verifier's infinite-loop check, and a retry-capable
image spent excessive time in analysis (`load3/` and `load4/`). The live
effect runs the source-derived one-buffer decision for each consumed buffer;
the generic native effect owns the queue lock, callback re-enable retries,
unbounded batches and exactly-once completion after a fault.

A generated in-Kbuild route replaced one callback registration, registered
the control queue after its original pointer store, and added two teardown
calls. The linked guest image contains the generated trampoline and generic
effect service. In a real 2-vCPU KVM guest, one `/dev/sg0` fd and one `/dev/sda`
fd stayed open while SCSI device resets and 4 KiB reads ran through every
phase. The backing disk's checksum was zero throughout.

| Phase | Route evidence |
| --- | --- |
| Native | Two resets; native counter 2 |
| Fault | One reset; faults 1, active 0, native 3, component 0 |
| Attached native | Two resets; native 5 |
| Source takeover | Eight resets; native 5, component 8, hardirq 8, faults 1 |
| Return to native | Four resets; native 9, component 8 |

Raw Kbuild route and image output: `results/m3-vq-drain-20261002/image-build.log`
and `build/route.tsv`; raw guest output:
`results/m3-vq-drain-20261002/live2/guest.log`. The guest reported Linux
`7.1.8-00199-gaaf9b2265c6b-dirty`, Ubuntu Clang/LLD 18.1.3, and
`M3_SCSI_PASS`. This is a live control-queue takeover, not request-queue or
block completion coverage.

Per-target cost: one generic locked virtqueue drain and conditional-completion
effect kind (302 kernel lines including headers and Makefile), one reusable
137-line generated route pass, one target layout contract, 142 oracle lines
and 59 runner lines. Zero arch headers and zero driver-source edits. The
effect is kernel `348145bbb`; no verifier change or arena isolation is used.
