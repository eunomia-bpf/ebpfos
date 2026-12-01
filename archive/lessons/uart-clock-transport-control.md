# Raising the virtual UART clock did not speed up result transport

A configurable device clock is not evidence of faster whole-image feedback. Measure the actual guest-to-host path before changing the admission harness.

## What happened

On 2026-10-10, WK's stock guests were still streaming compressed result archives after most load groups had completed. The canonical configuration has networking, PCI, virtio console, userspace I/O permission and `/dev/port` disabled. QEMU 8.2.2 exposes `isa-serial.baudbase`, so a bounded KVM control compared its default 115,200 setting with 1,843,200 using the same canonical image, four vCPUs, 512 MiB RAM and 256 KiB payload.

Commit `4b43788b` records this transport control and its negative result.

The first attempt with the global property and automatic serial routing produced only QEMU monitor output; no guest payload reached stdout before the 120-second timeout. Explicit `-serial stdio -monitor none` delivered the complete payload in both subsequent controls. Default-clock transfer took 25.402 seconds (26.622 including startup/cleanup); the higher-clock transfer took 36.808 seconds (53.278 total). Both decoded to the same exact 262,144 bytes. [Results](../../results/wk-uart-transport-20261010/result.json.gz), [executed control](../../results/wk-uart-transport-20261010/control.py.gz), [initial failed control](../../results/wk-uart-transport-20261010/control-automatic-serial.py.gz), and compressed serials alongside them retain the evidence. Generated control units were deleted; no canonical asset was copied.

The October 11 [baud-rate control/CSV](../history/wk-runs/wk-20261011T052645Z-uart-baud.md)
uses one real four-vCPU, 4-GiB L1 guest and the default QEMU UART clock.
BusyBox stty reports the requested 9,600/115,200/9,600/115,200 speeds.
Four identical 262,163-byte checksummed frames transfer in 9.52/9.53/9.49/9.74
seconds; independent saved-byte/timing readback matches every arm. This
separate baud control gives no improvement either; production transport
remains unchanged. No BPF load or entry runs. It does not identify the source
of console cost or measure whole-image incremental latency. Raw:
`results/wk-20261011T052645Z/uart-baud/`.

## Root cause

The exposed clock property alone did not improve the measured path. The control does not distinguish guest UART configuration, emulation/interrupt overhead and shared-host scheduling. Its initial monitor-only output establishes a routing prerequisite for this recipe, not an identified QEMU implementation defect. One sample per setting is not a general performance proof.

## Options and trade-offs

This clock control left the stock transport unchanged. A later [completed-record compression control](result-transport-compression.md) reduced serial payload bytes without changing the UART clock; its scoped result does not replace whole-rerun timing. A higher clock is cheap to configure but cannot support a speedup claim from this result. Alternative transports require actual image support and byte-complete measurement; changing the canonical image would also change the comparison cohort. This control ran no BPF entry or verifier load and does not measure a single-rule whole-image rerun. That timing still comes from the queued replay and its compilation, preparation, stock-load and audit phases.

Keeping the measured transport avoids an unsupported optimization; changing
routes or image features adds setup effort and needs another actual comparison.
These options preserve Linux and stock verification only when the tested
source/image cohort is accounted for. No setting here establishes P6 runtime
performance; the diagnostic measures result transfer, a P9 feedback cost.
[Design](../../docs/design.md), [executed control](../../results/wk-uart-transport-20261010/control.py.gz).

## Decision and rule location

[Design P9/Measurement](../../docs/design.md) owns whole-image timing; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution and immutable verifier semantics. Keep transport microcontrols distinct from admission deltas and completed rerun time.

## Notice it early

Verify explicit serial routing and a complete decoded payload before timing
the transport. Compare transfer time separately from startup and cleanup, and
retain a negative result rather than treating a configurable property as a
speedup. The monitor-only timeout and slower high-clock sample in `4b43788b`
exposed both setup and attribution risks.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [guest output attribution](interleaved-serial-records.md), [performance attribution](performance-attribution.md).

The October19 [tty regression execution/CSVs](../experiments/v-verifier/ENTRY-LOOP-BOUNDS-20261019/analysis.md) initially fails its stty wrapper in both native and inactive compiled windows:cannot perform all requested operations. That error equality receives no differential credit. A shared direct termios client checks successful tcsetattr/tcgetattr calls and speed restoration,then records the actual returned codes. The final32-record native/160-record compiled comparison matches,with64 compiled encoder calls. Its initial five-column output was invisible to the common checked-record extractor;use the existing four-column format instead of a separate report parser. Initial raw runs remain separate.
