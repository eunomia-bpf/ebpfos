# Interrupted or interleaved serial output changed verdict accounting

Kernel printk and partial guest shutdown can split structured result lines. Treating missing or malformed records as function verdicts can undercount admission or invent a rejection.

## What happened

[Canonical round notes](../history/m2-busybox-set-canonical-round-notes.md) record a split RC line undercounting `irq_fpu_usable` on 2026-10-03. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) records poweroff interleaving, three bitmap loaders killed before results, `WK_COMPLETE` host shutdown and retries of only missing records. Raw controls: `results/wk-transport-state-controls-20261008/`. Original partial compressed output remains retained.

## Root cause

The transport lost or interleaved evidence after or during a real load. Inference: failure to observe a complete record was confused with a semantic verdict.

## Options and trade-offs

Parsing any fragment maximizes apparent coverage but risks false outcomes. Discarding all partial batches loses complete measurements. Preserving complete records and retrying only missing loads on the same frozen inputs costs recovery effort and limits duplicate work. It keeps stock behavior unchanged and fits honest P9 measurement; successful transport says nothing about source execution or speed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) requires raw KVM output; [WK recovery protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) separates transport failures from verdicts.

## Notice it early

Look for complete named checks and end records. Keep timeout, loader kill, boot stall and verifier rejection as different outcomes.

## Related lessons

[global verification attribution](global-verification-attribution.md), [test run not execution](test-run-not-execution.md), [offline cache validity](offline-cache-validity.md).
