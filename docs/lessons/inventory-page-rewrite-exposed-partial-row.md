# An inventory page rewrite exposed an incomplete CSV row

## Observed failure

At 2026-10-10 12:36 UTC, the M2 age-queue reader failed on `r["date"] < "2026-10-07"`: `TypeError: '<' not supported between instances of 'NoneType' and 'str'`. A subsequent complete read succeeded. No raw was deleted from the failed queue read. The [diagnostic CSV](inventory-page-rewrite-exposed-partial-row.csv) preserves the failure and scoped host checks; no compiler or KVM execution is claimed.

The [inventory writer](../../scripts/results-records.py) used `Path.write_text` on each live CSV page. Inference: a reader reached the file during truncation/rewrite, obtaining an incomplete row. The original partial bytes and writer process were not captured, so this observation does not establish which concurrent writer produced it.

## Repair and limits

Pages now write to uniquely named temporary files in the same directory, flush, preserve the existing mode and replace the live path atomically. Interrupted publication leaves the prior page intact; temporary files are removed. The host check interleaves repeated actual page publications with an independent CSV reader and separately injects a publication failure. Readers observed complete pages, and the failed replacement retained prior bytes.

This repairs individual-page visibility. It does not create a transaction across inventory pages, prevent stale concurrent updates or establish crash durability. Retrying an incomplete inventory is preferable to treating missing cells as absent runs. Raw cleanup still compares every selected analysis and CSV with the pushed commit under [AGENTS.md Execution evidence](../../AGENTS.md). The repair changes no compiler input, verifier rule, runtime behavior or admission count.
