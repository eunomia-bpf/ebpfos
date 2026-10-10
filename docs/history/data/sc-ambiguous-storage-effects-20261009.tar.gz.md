# Ambiguous native declarations: compiler effects

Raw: `results/sc-ambiguous-storage-effects-20261009.tar.gz`. Key data: [sc-ambiguous-storage-effects-20261009.tar.gz.001.csv](sc-ambiguous-storage-effects-20261009.tar.gz.001.csv), [sc-ambiguous-storage-effects-20261009.tar.gz.002.csv](sc-ambiguous-storage-effects-20261009.tar.gz.002.csv), [sc-ambiguous-storage-effects-20261009.tar.gz.003.csv](sc-ambiguous-storage-effects-20261009.tar.gz.003.csv), [sc-ambiguous-storage-effects-20261009.tar.gz.004.csv](sc-ambiguous-storage-effects-20261009.tar.gz.004.csv), [sc-ambiguous-storage-effects-20261009.tar.gz.005.csv](sc-ambiguous-storage-effects-20261009.tar.gz.005.csv).
The prior analysis's technical details remain in CSV. This condensation uses
published extracts and runs no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| All matching native SSA declarations constrain memory effects | 0 credited; WK admission pending | KVM differential pending; saved guarded/merged builds and both compiler suites pass. |

## Current result and open problems

The CSV records removed and added unattributed effects against baseline `b2526d1e`, their reasons, writers and CORE names. Added effects remain retained; none is silently discarded to improve the headline. Native-view effects resolve while fields, call targets, callback arguments, static bindings, other unattributed writes and canonical compiler inputs remain unchanged. The same new control refuses under the baseline. Known field sets remain open; there is no admitted dispatch or source closure. These are host compiler diagnostics, with no guest execution inferred.

Commands, diagnostic failures and recorded identities remain in the extracts.
Missing identity fields remain unknown. Source inventories and artifact/ELF
classifications are build diagnostics. Selected identical log repetitions
retain occurrence counts and first/last source coordinates without their
full ordering. No saved success token establishes whole-image execution,
BusyBox, arbitrary interleavings or a semantic proof.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `bf10d959`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
