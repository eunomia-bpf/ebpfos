# Native write-domain archive audit

Raw: `results/sc-ambiguous-write-domains-20261009-archive-audit.json`. [Key CSV](sc-ambiguous-write-domains-20261009-archive-audit.json.001.csv) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Saved archive/source comparison | None; metadata only | No differential execution. |

## Current result and open problems

The CSV preserves the archive inventory, owned-source identities and compiler checks, including the same final controls failing before the rule. This is bookkeeping for the [compiler record](sc-ambiguous-write-domains-20261009.tar.gz.md); artifact classifications and source comparisons establish no admission or guest execution.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw was retired by DA after the analysis and extract push `7dfc970a`, as recorded in the [INDEX](INDEX.md). Historical paths identify the original record; no raw reread or new execution is claimed.
