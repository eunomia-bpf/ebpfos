# Source-bearing provider selection (2026-10-05)

The existing provider-target table contained four bindings to `put_pid`,
`free_percpu` or `vfs_get_tree` whose admitted diagnostic objects were
classified `probe_only` by the retained-source audit. A passing synthetic
load of those objects does not establish a compiled callable export.

`source_providers.py` intersects the compiler coverage, the matching-image
guest admissions, and the retained-source audit. It emits only unique,
source-bearing, admitted names as provider coverage and filters the target
table to those names. On the pinned 891-object cut it found **115** eligible
provider exports and retained **27 of 31** prior binding rows. The four
probe-only bindings are excluded. The focused regression includes a
probe-only admission, a stale admission, and duplicate names.

Raw filtered tables and the unchanged matching-image nine-batch KVM baseline
are in `results/u-audit-20261005/`. The baseline remains **891 compiled /
224 admitted**, with **165** denied native imports, **0** exclusive-map and
**0** unregistered-effect first failures. This selection repair itself moves
**0 compiled / 0 admitted / 0 composed**; candidate source-body retries are
measured separately before selection. Synthetic-entry admission is not live
execution; arena compatibility provides isolation, not verification.
