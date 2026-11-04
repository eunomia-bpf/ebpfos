# Code-transport archive audit

Raw: `results/sc-code-transport-fields-20261009-archive-audit.json`. [Key CSV](sc-code-transport-fields-20261009-archive-audit.json.001.csv) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Saved archive/source comparison | None; metadata only | No differential execution. |

## Current result and open problems

The CSV preserves the saved archive inventory, owned-source identities and compiler checks. This is bookkeeping for the [compiler record](sc-code-transport-fields-20261009.tar.gz.md); it establishes no stock admission or guest execution.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `4dd39fe3`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
