# Context-transfer readmission records

This directory collects the original reports below. The [collection manifest](collection.config.json) lists each report, its transcribed settings and its original counts. These are historical records; this index adds no compiler, loader or guest execution.

Original cohort: [wk-context-readmission-20261018T230626Z](wk-context-readmission-20261018T230626Z/analysis.md). Its report records a four-vCPU, 4096-MiB guest on the repaired entry-boundary image; its [reported setup](wk-context-readmission-20261018T230626Z/reported-setup.config.json) retains the original compiler and image identities.

| Original count field | Value |
|---|---:|
| `selected_historical_names` | 46 |
| `compiled_bodies` | 22 |
| `own_body_admitted` | 12 |
| `complete_objects_admitted` | 11 |
| `new_links` | 0 |
| `new_witnesses` | 0 |
| `successful_KVM_guests` | 1 |
| `QEMU_attempts` | 2 |
| `pre_guest_source_failure` | 1 |

All values are copied from the original [counts](wk-context-readmission-20261018T230626Z/counts.csv). Own-body and complete-object admission precede entry-context requirements; those requirements still prevent publication and execution in this cut. The source report separately retains the source-path failure and failed boot, so they are not verifier refusals. It also records later retirement of the raw corpus; published extracts remain, and a fresh raw replay is unavailable from those retired inputs.
