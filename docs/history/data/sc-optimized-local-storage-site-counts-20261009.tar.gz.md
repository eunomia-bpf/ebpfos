# Distinct write sites and refined storage descriptions

Raw: `results/sc-optimized-local-storage-site-counts-20261009.tar.gz`. [Original key data](sc-optimized-local-storage-site-counts-20261009.tar.gz.001.csv) retains the earlier extracted observations. Saved source, complete site deltas, corrected summary, report diff and former reports: [sc-optimized-local-storage-site-counts-20261009.tar.gz.source.001.csv](sc-optimized-local-storage-site-counts-20261009.tar.gz.source.001.csv), [sc-optimized-local-storage-site-counts-20261009.tar.gz.source.002.csv](sc-optimized-local-storage-site-counts-20261009.tar.gz.source.002.csv).

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Compare write-site identity separately from its changing description | 0 credited | Saved before/after report correction only; no compiler, verifier or guest launched |

## Current result and open problems

The prior local-storage summary compared entire JSON records. A changed `btf_object` on an existing site was consequently counted as both a removed and an added record. The saved `count.py` instead identifies sites by `(function, instruction, reason)`. Its corrected summary distinguishes resolved sites from refinements and records no new write sites. The source CSVs retain each resolved record and every before/after refinement without treating a refined description as an additional effect.

The saved checks and independent reading of these deltas agree: refined records retain reason, address and value, changing only `btf_object`; corrected totals balance. Per-function CORE attribution is preserved in the corrected summary. `print_worker_info` is a refinement, and the bitmap writers each retain a refined site alongside resolved sites. Targets, dispatches and call/field sets are unchanged by this reporting correction.

This supersedes the numerical interpretation in the [original local-storage analysis](sc-optimized-local-storage-20261009.tar.gz.md), whose saved commands, failing/passing host controls, source identities and image limitation remain valid. The original summary is retained as historical evidence, not silently overwritten. APIC and clock-source obligations remain open; no field set closes. Improved effect descriptions establish no stock admission, native/BPF execution, boot or BusyBox result.

## Retention

Raw remains until this report and every CSV are pushed and actual file/member timestamps are older than a day. [INDEX](INDEX.md) records retirement; historical paths name the original evidence.
