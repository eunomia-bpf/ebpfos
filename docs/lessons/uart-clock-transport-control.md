# Raising the virtual UART clock did not speed up result transport

A configurable device clock is not evidence of faster whole-image feedback. Measure the actual guest-to-host path before changing the admission harness.

## What happened

On 2026-10-10, WK's stock guests were still streaming compressed result archives after most load groups had completed. The canonical configuration has networking, PCI, virtio console, userspace I/O permission and `/dev/port` disabled. QEMU 8.2.2 exposes `isa-serial.baudbase`, so a bounded KVM control compared its default 115,200 setting with 1,843,200 using the same canonical image, four vCPUs, 512 MiB RAM and 256 KiB payload.

The first attempt with the global property and automatic serial routing produced only QEMU monitor output; no guest payload reached stdout before the 120-second timeout. Explicit `-serial stdio -monitor none` delivered the complete payload in both subsequent controls. Default-clock transfer took 25.402 seconds (26.622 including startup/cleanup); the higher-clock transfer took 36.808 seconds (53.278 total). Both decoded to the same exact 262,144 bytes. [Results](../../results/wk-uart-transport-20261010/result.json.gz), [executed control](../../results/wk-uart-transport-20261010/control.py.gz), [initial failed control](../../results/wk-uart-transport-20261010/control-automatic-serial.py.gz), and compressed serials alongside them retain the evidence. Generated control units were deleted; no canonical asset was copied.

## Cause and limits

The exposed clock property alone did not improve the measured path. The control does not distinguish guest UART configuration, emulation/interrupt overhead and shared-host scheduling. Its initial monitor-only output establishes a routing prerequisite for this recipe, not an identified QEMU implementation defect. One sample per setting is not a general performance proof.

## Decision and trade-offs

WK leaves its stock transport unchanged. A higher clock is cheap to configure but cannot support a speedup claim from this result. Alternative transports require actual image support and byte-complete measurement; changing the canonical image would also change the comparison cohort. This control ran no BPF entry or verifier load and does not measure a single-rule whole-image rerun. That timing still comes from the queued replay and its compilation, preparation, stock-load and audit phases.

[Design P9/Measurement](../design.md) owns whole-image timing; [AGENTS.md](../../AGENTS.md) owns honest execution and immutable verifier semantics. Keep transport microcontrols distinct from admission deltas and completed rerun time.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [guest output attribution](guest-output-attribution.md), [performance attribution](performance-attribution.md).
