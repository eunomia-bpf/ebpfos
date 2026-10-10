# Deferred stack-code archive audit

Raw: `results/sc-stack-code-transport-20261009-archive-audit.json`. [Key CSV](sc-stack-code-transport-20261009-archive-audit.json.001.csv) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Saved archive and compiler-control checks | None; bookkeeping only | No differential execution. |

## Current result and open problems

The CSV preserves the saved archive inventory, source ownership and checks, including passing candidate/failing baseline controls and unchanged canonical effects. The [compiler record](sc-stack-code-transport-20261009.tar.gz.md) owns the substantive deferred result; archive hashes and counts establish no admission or guest execution.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `3db5afc7`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
