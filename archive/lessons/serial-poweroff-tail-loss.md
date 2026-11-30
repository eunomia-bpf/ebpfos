# Guest power-off cut off a completed export

A guest exit marker can arrive before its measurements finish travelling over
the serial console. Successful guest work does not supply missing evidence.

## What happened

On 2026-10-10, [7c14160c](https://github.com/eunomia-bpf/ebpfos/commit/7c14160c0100a201730b9297ae963014be0a3562)
retained the failed export beside the corrected fresh KVM run.
The first [REP store run](../../experiments/proto/archive/native-abi/rep-stos-fault-progress/analysis.md)
reported `PX3_EXIT=0`, began its base64 log export, and powered off before
`LOGS_END` reached the host. The exact `[    2.469396] reboot: Power down`
notice appeared inside the output, followed by a truncated archive tail.
The runner returned zero and extracted only the exit record. Post-run
inspection found no complete archive and rejected all case-total claims.
Raw `results/px3-rep-stos-fault-progress-20261010-01/` retains the unchanged
compressed console, original runner and explicit audit metadata. Its exit,
notice and audit failure are included in the
[CSV](../../experiments/proto/archive/native-abi/rep-stos-fault-progress/measurements.csv).

Run `02`, with unchanged module source, delayed power-off one second after
export and retained the complete end marker and archive. Its full gzip
checksum passed; all 514 raw setup/case/result records matched the extracted
512 cases and totals. Raw `results/px3-rep-stos-fault-progress-20261010-02/`
is cited by the same analysis and adjacent CSV. This was another real KVM
boot, not a reconstruction of the first run.

## Root cause

The first guest terminated while serial output was still in flight. That is
an inference from the saved stream's missing end/tail and the complete export
after the power-off delay. Removing the known inserted notice cannot invent
the missing bytes. An exit-zero check alone let the first runner silently
accept an incomplete export.

## Options and trade-offs

A short delay outside the measurements adds export time and made this small
run complete. Requiring the end marker and a checksummed archive detects the
actual observed loss. Neither promises a fixed delay will drain all future
payloads. An explicit acknowledged export or separate output device costs
more harness work and could remove that timing assumption. Silently accepting
an exit row or guessed reconstruction would lose the measurements.

These changes affect output transport after the measured work, with no change
to Linux instruction semantics or stock verification and no measured runtime
speed gain. Reliable evidence supports [design Measurement](../../docs/design.md).

## Decision and rule location

The prototype runner now requires `LOGS_END` before accepting the export and
keeps the existing full gzip check. [AGENTS.md Execution evidence](../../AGENTS.md)
owns the evidence requirement. These checks catch an observed transport bug;
they add no compiler, admission or provenance gate. The incomplete run stays
reported alongside the successful run, with no unsupported execution totals.

## Notice it early

Check the export terminator, archive checksum and retained case count even
when the guest exits zero. Keep missing-tail failure distinct from an exact
recoverable notice insertion. Preserve the earlier runner and original
console when a transport change requires a fresh guest.

## Related lessons

[Interleaved serial records](interleaved-serial-records.md),
[Exit after success markers](qemu-exit-ignored-after-success-markers.md),
[Printk-buffer loss](printk-buffer-drops-completed-cases.md).

## Native-set export recurrence, 2026-10-12

The scoped native-set guest completed all 19 load checks, but its power-off
notice split a base64 line before the export terminator. The default decoder
accepted letters from `reboot: Power off not available: System halted instead`
as encoded data; gzip then reported a missing end marker and tar inspection
lost five verifier members. Removing exactly that observed notice recovered a
valid gzip CRC and all 38 JSON/log members, without reconstructing missing
bytes or running another program. The unmodified console and corrupted
archive remain beside `final.verifiers.recovered.tar.gz` and
`final.transport-recovery.json.gz` in `results/sc-native-set-20261012/`.
The runner now delays power-off and checks the complete gzip and member set.
An exit marker or partial tar scan still cannot establish export completeness.
