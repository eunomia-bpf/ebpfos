# Completed-record compression reduced stock-guest transport time

## What happened

WK's changed-rule replay spent 691 seconds in stock load batches while compressed saturated logs travelled over the canonical guest's serial console. A prior [UART clock control](uart-clock-transport-control.md) slowed the measured path, so a new control changed compression after loading rather than the image or clock.

One stock KVM guest transferred two real saved loader triplets six times, alternating BusyBox gzip and checksummed zstd level 1. The same complete 16,783,360-byte tar became 329,834 versus 154,694 bytes. Transfers took 14.828–14.872 versus 6.761–6.983 seconds; every recovered tar and all six records were byte-identical. A separate ordinary WK KVM guest admitted the actual named `to_ratio` body through the new transport. [Analysis and adjacent CSV](../history/wk-runs/wk-20261010T110731Z-result-compression.md) cite `results/wk-20261010T110731Z/result-compression/`, executed scripts and compressed serials.

## Cause and scope

The stronger measured compression reduced bytes sent over the same transport; this is an inference supported by smaller payloads and shorter transfers. The fixed-order, single-guest comparison does not isolate shared-host scheduling or establish a whole-rerun speedup. Selected saturated logs compress differently from arbitrary outputs. The previous 35.10-minute single-plugin rerun still exceeds the minutes target; its replacement timing is pending.

## Implementation and trade-offs

A small static helper encodes completed records after loader children finish. Host decoding checks the zstd frame and streams gzip output, retaining the original tar members and existing report readers. This trades one derived helper and host transcoding for fewer serial bytes; memory is bounded inside the helper. Frozen snapshots without it retain gzip. Checksummed decoding preserves the existing protection against observed incomplete/corrupt console archives; nine corruption controls refuse damaged streams. Host controls are diagnostics; the distinct real KVM integration supplies the execution evidence.

## Rule location and early signal

[Design P9](../design.md) owns feedback latency; [AGENTS.md](../../AGENTS.md) owns execution claims and evidence retention. Compare full decoded records as well as elapsed transport time, then measure the complete changed-rule rerun separately. This codec changes completed output transport, not compiler IR, BPF bodies, verifier semantics or limits.
