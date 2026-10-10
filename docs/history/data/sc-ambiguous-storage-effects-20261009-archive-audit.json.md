# Ambiguous-declaration archive audit

Raw: `results/sc-ambiguous-storage-effects-20261009-archive-audit.json`. Key data: [sc-ambiguous-storage-effects-20261009-archive-audit.json.001.csv](sc-ambiguous-storage-effects-20261009-archive-audit.json.001.csv).
The prior analysis's technical details remain in CSV. This condensation uses
published extracts and runs no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Saved archive/source comparison | None; metadata only | No differential execution. |

## Current result and open problems

The CSV preserves the saved audit fields: archive inventory, owned-source identities and compiler checks. This is bookkeeping for the [compiler record](sc-ambiguous-storage-effects-20261009.tar.gz.md), with no guest or admission claim.

Commands, diagnostic failures and recorded identities remain in the extracts.
Missing identity fields remain unknown. Source inventories and artifact/ELF
classifications are build diagnostics. Selected identical log repetitions
retain occurrence counts and first/last source coordinates without their
full ordering. No saved success token establishes whole-image execution,
BusyBox, arbitrary interleavings or a semantic proof.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `bf10d959`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
