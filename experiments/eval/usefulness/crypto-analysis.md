# Crypto policy benefit remains WK work

EV completes native and unchanged-copy controls for a real libsodium
secretbox encryption/authenticated-decryption client using protected state.
All six payload/mode combinations have zero revised-policy samples in the
EV snapshot. No crypto speedup or counted target execution is established.
[Readiness, including missing samples](crypto-readiness.csv),
[C client](sodium_crypto.c), [runner](../crypto_run.py), [partial reader](../crypto_report.py).

The proposed target remains ordinary `mm/vma.c:is_mergeable_anon_vma`,
already linked at its own entry, with the existing EV39 full-C source change;
there is no scheduler policy or existing extension hook. Earlier
[dynamic-pool benefit and negative cases](resize-analysis.md) remain separate
evidence; they cannot substitute for these missing crypto measurements.

WK has already resumed the remaining six arms. Reuse saved control outputs;
for a fresh restart use a new work directory because the original policy
guest staging tree already exists. The continuation records a host
FileExistsError with zero KVM calls before selecting a new subtree. Extend
the reader for revised/ordered/counted results: its published scope is the
EV snapshot only. The old planned full reader in raw storage is unfinished.

Raw EV snapshot: `results/ev-eval-20261017-42/ev-handoff/`; initial failed guest: `results/ev-eval-20261017-42/diagnostic-unlock-order/`. WK owns subsequent results under `primary/`. This snapshot contains only two corrected KVM controls.

WK completed the remaining policy/counter arms;see [full8-boot continuation and CSVs](../crypto-continuation/analysis.md). After both partial and complete analyses/extracts were pushed,the EV42 owned build/raw were retired per coordinator instruction. This historical two-control section is unchanged in scope;its raw paths are no longer locally available. EV39 foundation inputs remain.
