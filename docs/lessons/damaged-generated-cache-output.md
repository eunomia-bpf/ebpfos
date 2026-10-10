# A zero-byte cached output interrupted a whole-image replay

On October 10, WK's frozen single-plugin replay `033216` completed 21,321 of
21,322 compile rows before restoring `putname`'s types-stage output failed.
The cache expected SHA256
`591f24c7eaa9f51f987d1b2c4002944f649003c8b93930229c1c30b7e1f52171`,
but its generated compressed blob contained zero bytes. Python's gzip
decompression of that input returned empty bytes; the existing content check
correctly refused them. The source of the truncation is unestablished.

The repair preserves the observed bad bytes and diagnostic, treats the
invalid command output as a cache miss, and reruns its producer. A regenerated
output replaces the invalid blob atomically. It does not supply an empty IR
unit or classify the cache fault as a compiler rejection. The actual frozen
`putname` control executed only the types stage, reused the other stages,
compiled successfully in 1.958 seconds and completed all 21,322 compile rows.
The malformed bytes remain compressed under `invalid-cache-outputs/`.

[Observed bytes and interruption](../../results/wk-cache-faults-20261010/observation.json.gz),
[repair result](../../results/wk-cache-faults-20261010/repair-result.json.gz) and
[executed source](../../results/wk-cache-faults-20261010/repair.py.gz) retain
the evidence. The interrupted trial's 728.401 seconds are partial compilation
time, not completed incremental admission timing. The repair control is host
compilation only; KVM load preparation and admission remain outstanding.

The exception also left the replay queue's `.running.json` marker behind;
`pending()` only consumes the original `.json` name, so the replay was no
longer queued. The harness now retains explicitly incomplete phase/error
evidence and renames interrupted requests as failed. A separately queued
fresh trial follows the current canonical batch; it does not silently turn
a warm recovery into the original trial's end-to-end time. The interrupted
marker regression checks retained failure evidence and no publication.

Stopping preserves strict content validation but delays feedback until
manual recovery. Recomputing a damaged generated output retains strict
validation and avoids discarding other unchanged results, at the cost of
one producer invocation and a small retained fault record. This recovery
covers command outputs, not arbitrary extraction/source-blob repair.
[Design P9](../design.md) owns content reuse; [AGENTS.md](../../AGENTS.md)
requires raw failure evidence. The regression damages a real cached output,
checks producer reexecution and repaired bytes, then checks the next reuse.
