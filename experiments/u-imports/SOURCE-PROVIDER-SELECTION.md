# Source-bearing provider selection (2026-10-05)

The existing provider-target table contained four bindings to `put_pid`,
`free_percpu` or `vfs_get_tree` whose admitted diagnostic objects were
classified `probe_only` by the retained-source audit. A passing synthetic
load of those objects does not establish a source-bearing provider.

`source_providers.py` intersects the compiler coverage, the matching-image
guest admissions, and the retained-source audit. It emits only unique,
source-bearing, admitted names as provider coverage and filters the target
table to those names. On the pinned 891-object cut it found **115** eligible
provider candidates and retained **27 of 31** prior binding rows. The four
probe-only bindings are excluded. The focused regression includes a
probe-only admission, a stale admission, and duplicate names.

The generic first-denial frontier then retried all **165** rejected native
calls by retaining each denied callee's linked source body in its caller.
It compiled **75** BPF objects; all **75** failed a stock-verifier load in
one four-vCPU KVM guest on the exact registration image. No candidate was
selected. This static source composition is not a call between independently
loaded compiled exports. The remaining full cut is **891 compiled / 224
admitted**, with **165** native-permission, **0** exclusive-map and **0**
unregistered-effect first failures. It moved **0 compiled / 0 admitted /
0 composed** functions.

Raw filtered tables, compile coverage, candidate guest log and unchanged
matching-image nine-batch KVM baseline are in `results/u-audit-20261005/`.
Synthetic-entry admission is not live execution; arena compatibility
provides isolation, not verification.
