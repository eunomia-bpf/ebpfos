# Unrelated summary rows overwrote the selected operation rate

A summary parser can find the requested benchmark row and then overwrite its value while parsing another row. Plausible finite numbers do not establish the rate belongs to the selected operation.

## What happened

The [July 30 mdtest implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq2-mdtest-cold-metadata-implementation.md) records the first parser expecting a colon absent from official mdtest output and allowing nonmatching rows to overwrite a prior match. The repair followed the whitespace format, parsed into a local value, and committed it only after exact operation-name matching. It required exactly one summary and row per operation; host feasibility parsed six create/stat/remove summaries. No new guest rate or performance result followed from parser conformance.

## Root cause

The parser updated shared result state before deciding whether the parsed row represented the requested operation, while also assuming the wrong output syntax.

## Options and trade-offs

Parse locally, check the producer’s actual row identity and only then store the result, at small report-adapter effort. Permissive numeric extraction is cheap but can attribute another operation’s rate. Recomputing from wall time measures a different quantity. The repair preserves evidence attribution without changing Linux source, stock admission or runtime cost. Today’s native/compiled comparisons must retain the actual producer’s operation and statistic.

## Decision and rule location

The historical parser used exact row selection and isolated parse state. [Design Measurement](../design.md), [slowest-rank aggregate](slowest-rank-throughput-aggregate.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own the reported quantity.

## Notice it early

Place unrelated summary rows after the selected row, change their values, and verify the chosen operation’s result is unchanged. Check real producer output rather than a hand-written assumed format.
