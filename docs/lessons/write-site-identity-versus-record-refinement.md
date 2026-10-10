# Comparing whole records double-counted refined write sites

## What happened

The [saved SC site-count correction](../history/data/sc-optimized-local-storage-site-counts-20261009.tar.gz.md) follows the optimized local-storage comparison. Its first summary compared complete JSON records. When an existing site's `btf_object` changed, that record appeared removed from the old set and added to the new set. The original summary therefore conflated refined descriptions with resolved or new writes.

## Cause and repair

The saved `count.py` uses `(function, instruction, reason)` as site identity, checks uniqueness and compares descriptions only after matching sites. The adjacent source CSVs retain that writer, the corrected summary, every resolved site and every refinement. Refined records keep address, value and reason; only the storage-object description changes. The original reports and correction diff remain in those CSVs.

Identity fields must follow the actual producer and observation scope. Comparing complete serialized records is simple but confuses changed attributes with new events. Matching documented site keys costs a small report calculation and preserves both description changes and distinct effects. Dropping refinements hides uncertainty; counting them as new writes inflates the result. This correction changes no compiler IR, target set, verifier behavior or runtime performance.

## Scope and rule location

This is a historical host reporting repair, with no new admission or differential execution. Current evidence rules remain in [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence). APIC/clock-source obligations, actual stock admission and native/BPF execution stay separate from a more accurate effect report.
