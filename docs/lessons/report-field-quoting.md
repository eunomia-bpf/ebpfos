# TSV output corrupted original assembly fields

Raw source assembly and diagnostics can contain characters that a tab-separated report treats as delimiters. Unquoted fields change the evidence when parsed.

## What happened

The 2026-10-05 [opcode archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md), Preserve source fields in C++ data reports, records twenty-four host controls at `results/q-kop-report-fields-20261005/`. The original lesson specifically identifies tabs, newlines and quotes; these are report controls, not stock admission or execution.

## Root cause

Inference: source text was assumed to fit a one-line unescaped TSV cell. The consumer then saw different fields or rows from those emitted.

## Options and trade-offs

Replacing unusual bytes makes output simpler but loses original source evidence. Byte-preserving quoting with a matching parser requires small reporting effort and keeps comparisons honest. A binary format also preserves bytes but makes inspection less convenient. Neither choice changes Linux behavior, verifier acceptance or runtime speed; the benefit is accurate compiler diagnostics under P9.

## Decision and rule location

[AGENTS.md Safety invariant](../../AGENTS.md) requires raw failures honestly; the report writer/parser owns escaping rather than adding product policy.

## Notice it early

Round-trip fields containing every delimiter and embedded quote. Compare recovered bytes to the original, not just row counts.

## Related lessons

[stale output files](stale-output-files.md), [guest output attribution](guest-output-attribution.md), [explicit relocations](explicit-relocations.md).
