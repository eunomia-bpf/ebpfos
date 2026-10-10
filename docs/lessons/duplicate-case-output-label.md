# Two observed fields used the same output label

A dictionary can silently overwrite a measured value when the producer prints
the same key twice. A plausible surviving value is not the complete observation.

## What happened

On 2026-10-10, [9d942b06](https://github.com/eunomia-bpf/ebpfos/commit/9d942b06df8a223461e0ae63165de6c8d7c44bed)
retained `a_third_faults` twice per third-fault row: first the page-two count
(zero), later the third-sleep total (three). The initial extractor failed
before writing CSV. The repair preserves both by source-schema position,
renames the first `a_page_two_faults` and checks unique CSV names. The client
label was corrected after the run; executed behavior and values were unchanged.
[Analysis and 56-row CSV](../../experiments/proto/mapping-copy-third-fault/analysis.md)
cite compressed `results/px1-mapping-copy-third-fault-20261010a/`; there was
no guest rerun or replacement value.

## Root cause

Two source counters shared one textual label. An ordinary key/value dictionary
would lose the earlier counter; the actual producer/schema identifies both
positions. [Reporting repair](../../experiments/proto/mapping-copy-third-fault/extract.py).

## Options and trade-offs

Accepting the last key is cheap and loses evidence. Dropping every row is
honest but discards recoverable data. Explicit source-schema recovery costs
reader analysis and preserves both original values; fixing the producer
prevents recurrence without rewriting raw. A generic duplicate-tolerant parser
would conceal future collisions. These reporting choices change no Linux or
verifier behavior and supply no performance gain, consistent with
[design Measurement](../design.md).

## Decision and rule location

The correction lives in the source-specific extractor and client output.
[AGENTS.md Execution evidence](../../AGENTS.md) owns original raw retention
and truthful analysis; no product identity gate is introduced.

## Notice it early

Compare the ordered key list with its unique-key count before dictionary
construction. Recover collisions only from the actual producer/schema, retain
raw labels and distinguish post-run reporting fixes from executed code.

## Related lessons

[Result outcome columns](result-outcome-column-selection.md),
[headerless tables](headerless-result-tables.md),
[third-fault evidence](px1-mapping-copy-third-fault.md).
