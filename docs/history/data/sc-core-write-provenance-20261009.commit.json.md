# SC storage-write rule publication record

Raw: `results/sc-core-write-provenance-20261009.commit.json`. [Key CSV](sc-core-write-provenance-20261009.commit.json.001.csv) preserves every saved publication field and the prior analysis. The [archive analysis](sc-core-write-provenance-20261009.tar.gz.md) describes the host comparison, retained uncertainty and incomplete inspector; the [archive audit](sc-core-write-provenance-20261009.tar.audit.json.md) records saved compression checks.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Preserve the saved storage-write rule publication separately from measurement | 0 credited | Saved publication/source-match statements; stock WK admission and native/BPF execution pending |

## Current result and open problems

The saved record names commit `5865b17e413a98cdd2625cb9d5479e7f76022c86`, reports it pushed, lists the selected compiler/control/report paths, and records matching source and passing comparison checks. It also reports expanded raw removed after archiving. Those statements identify the historical publication; they do not describe today's dirty compiler or retire the compressed archive. The CSV keeps the archive identity separately from the commit.

No new compiler, verifier, compression audit or guest was run here. The timed-out inspector remains incomplete, no callback field set closes, and APIC/clock-source obligations remain open in the linked comparison. Publication and source agreement establish neither stock admission nor executed differential behavior. Kernel boot and BusyBox remain unmeasured.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `eaf2012c`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
