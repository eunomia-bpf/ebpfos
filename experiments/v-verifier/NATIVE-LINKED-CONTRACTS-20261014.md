# Compose contracts during one type pass

| Rule / WK group | Size | Newly admitted | Differential |
|---|---:|---:|---|
| Compose native pointer requirements after checked memory-contract emission | 69 | **0** | 4,096 fresh native/eBPF records match |

[CSV](NATIVE-LINKED-CONTRACTS-20261014.csv). **17 objects change; all 17 stop before their bodies**: the saved measurement caller passes `map_value` where the new global contract requires `ptr_, trusted_ptr_, rcu_ptr_`. The remaining 52 retain their body rejections. No original is newly admitted; this group is **not accepted**. WK containing admission remains pending.

The earlier terminal-unit check ran typing twice and hid the ordering defect. This check restores **68 exact WK linked pre-type units**, retaining real support bodies, and its one standalone unit. Both arms use frozen `af5131125` plus the `86c1a3c03` header; only the additional contract-composition phase differs. All original and support bodies pass LLVM differential comparison. **59 host controls pass**; the old compiler reproduces the new late-contract regression. Existing explicit, nullable, untrusted and scalar-buffer controls remain.

Raw: `results/v-native-linked-contracts-20261014/`. The paired comparison selects 69 prior and 69 new KVM receipts; an additional identical-object 69-load arm remains recorded. Image `fd75117ab8d1`, checker `215e4ffe8`, four CPUs/4 GiB, field permissions and budgets stay fixed. No full-image preparation/run, native export, verifier, per-CPU lowering or KOperation change.

The fresh differential reuses the [representative forwarder](NATIVE-NONNULL-CONTRACTS-20261014.md), including 2,048 calls to original native `fill_mg_cmtime` with zero request mask and 2,048 bypasses. Updated typing reproduces its prior bitcode byte-for-byte; separate native/eBPF guests match all 4,096 masks, seeds and completion counters. This executes the contract control, not the rejected BusyBox bodies. Initial fence-stage, receipt-as-binary, retired-input and unsuccessful ordering controls remain compressed. `checks.tar.gz` retains exact linked inputs, objects, compilers, sources, recipes and controls; `summary.json.gz` records identities and counts.
