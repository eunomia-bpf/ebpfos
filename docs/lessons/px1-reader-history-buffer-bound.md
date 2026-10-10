# A history-buffer bound must precede its indexed read

## What happened

The first [rollback pipe prototype](../../experiments/proto/rollback-consumed-pipe/README.md)
build on 2026-10-10 failed in GCC/G++ 13.3.0 before a guest launched. Retained
`results/px1-rollback-consumed-pipe-20261010a/build.log.gz` and
`failed-client.cpp.gz` show a fortified `read` diagnostic under
`-Werror=stringop-overflow=`: possible writing of at least 64 bytes into the
32-byte `Report::data` destination. The
[analysis](../../experiments/proto/rollback-consumed-pipe/analysis.md) and
adjacent [CSV](../../experiments/proto/rollback-consumed-pipe/measurements.csv)
retain the failed build separately from the 72-case corrected KVM run in
`results/px1-rollback-consumed-pipe-20261010b/`.

## Root cause

The client passed `data + bytes` and `sizeof(data) - size_t(bytes)` to `read`,
then checked the updated count afterward. GCC did not establish that the
signed count stayed inside the buffer before the pointer and unsigned
subtraction. The experiment's small payload plan was not a bound established
at that operation. No runtime buffer overflow was observed; the failure was
an honest host diagnostic and cannot be counted as KVM execution.

## Options and trade-offs

A check before the indexed read can establish the destination and remaining
capacity. Reading into a fixed temporary buffer simplifies that I/O extent
and adds one copy; the accumulated history still needs a capacity check
before copying. Suppressing the warning would leave the missing bound in
place. The corrected fixture uses the temporary buffer and checks the
append before `memcpy`, with all warnings still enabled.

## Decision and rule location

The bound belongs in the [client](../../experiments/proto/rollback-consumed-pipe/client.cpp)
where I/O and history accumulation occur. This repairs the diagnostic;
it changes no product rule or verifier behavior. The corrected KVM run
preserved complete reader histories in all 72 cases and joined all reader
processes. That bounded run is not a proof for arbitrary sizes.

## Notice it early

Inspect pointer offsets and unsigned remaining-length arithmetic before
the operation, including their seed values. A check after an indexed write
cannot protect that write. Keep a failed compiler run distinct from a
later successful guest run and retain both source and diagnostic.

## Related lessons

[Native buffer argument extents](native-buffer-argument-extent.md),
[complete output after rollback](px1-rollback-consumed-pipe.md),
[defined probe return state](probe-defined-return-register.md).
