# An inventory page rewrite exposed an incomplete CSV row

Concurrent readers need a complete CSV page. Truncating its live path can
expose partial rows, which cannot safely be treated as absent runs when
preparing a raw-output cleanup list.

## What happened

[7b9ed35a](https://github.com/eunomia-bpf/ebpfos/commit/7b9ed35ac03b2b4c3a9bdc96bd5669da5d5be5c6)
retains the repair and controls on 2026-10-10.

At 2026-10-10 12:36 UTC, the M2 age-queue reader failed on `r["date"] < "2026-10-07"`: `TypeError: '<' not supported between instances of 'NoneType' and 'str'`. A subsequent complete read succeeded. No raw was deleted from the failed queue read. The [diagnostic CSV](inventory-page-rewrite-exposed-partial-row.csv) preserves the failure and scoped host checks; no compiler or KVM execution is claimed.

## Root cause

The [inventory writer](../../scripts/results-records.py) used `Path.write_text` on each live CSV page. Inference: a reader reached the file during truncation/rewrite, obtaining an incomplete row. The original partial bytes and writer process were not captured, so this observation does not establish which concurrent writer produced it.

## Options and trade-offs

Retrying a complete inventory is cheap and preserves unknown status but
cannot prevent another partial read. Ignoring absent cells would produce an
unsupported cleanup list. A same-directory temporary file and atomic replace
cost an extra write and preserve complete individual pages; they do not
serialize writers or make all pages one transaction. A whole-inventory lock
or transaction adds coordination effort and is not established by this fix.
These orchestration choices preserve evidence without changing Linux behavior,
stock admission or runtime performance, fitting [design Measurement](../../docs/design.md).

## Decision and rule location

Pages now write to uniquely named temporary files in the same directory, flush, preserve the existing mode and replace the live path atomically. Interrupted publication leaves the prior page intact; temporary files are removed. The host check interleaves repeated actual page publications with an independent CSV reader and separately injects a publication failure. Readers observed complete pages, and the failed replacement retained prior bytes.

This repairs individual-page visibility. It does not create a transaction across inventory pages, prevent stale concurrent updates or establish crash durability. Retrying an incomplete inventory is preferable to treating missing cells as absent runs. Raw cleanup still compares every selected analysis and CSV with the pushed commit under [AGENTS.md Execution evidence](../../AGENTS.md). The repair changes no compiler input, verifier rule, runtime behavior or admission count.

## Notice it early

Keep incomplete rows fatal for cleanup selection and retry a fresh complete
read. Interleave the actual writer and reader, then inject a failed publication
to check that prior bytes survive. Keep stale updates and multi-page consistency
outside the claim made by the single-page control.

## Related lessons

[Shared document rewrites](shared-index-maintenance.md#shared-document-rewrite-lost-entries),
[raw retention before publication](raw-retention-before-data-publication.md),
[publication-scoped index checks](shared-index-maintenance.md#index-check-crossed-publication-snapshot).
