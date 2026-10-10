# A matching native comparison can use an invalid source alias

The saved `alias-fixture-note.txt` in the [byte-region record](../history/data/p-byte-regions-20261009.tar.gz.md)
says earlier fixtures accessed a 64-bit object through an `unsigned` pointer
and classifies those native comparisons as diagnostics only. Its adjacent
schema CSV preserves the complete note. The two nested attempt CSVs retain
matching saved native/eBPF CASE payloads, commands and verifier results;
matching observations do not remove that source limitation.

The note reports a later fixture using separate `unsigned` and
`unsigned long` arrays. The recovered nested attempts do not establish that
later fixture's execution. This review reproduces no compiler behavior and
runs no guest.

Use source-valid typed storage in the native oracle and retain an invalid
earlier control separately when repairing it. Stock admission and matching
bytes cannot establish C source validity. The current control lives in
[narrow_bits_driver.c](../../experiments/p-inline-asm/narrow_bits_driver.c);
the [design's measurement section](../design.md) owns differential evidence.
