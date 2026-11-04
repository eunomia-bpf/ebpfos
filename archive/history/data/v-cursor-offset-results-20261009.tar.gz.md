# Cursor pointer results: saved offset ABI

Raw: `results/v-cursor-offset-results-20261009.tar.gz`. Key data: [v-cursor-offset-results-20261009.tar.gz.001.csv](v-cursor-offset-results-20261009.tar.gz.001.csv).
The prior analysis's technical details remain in CSV. This condensation uses
published extracts and runs no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Same-object cursor results use offsets | Unmeasured; no Linux-function/WK credit | Saved final KVM `v_cursor_outputs`: 4096 paired cases, zero differences; first arguments 1–256. |

## Current result and open problems

Compiler base `66db43fe` plus the rule used other frozen WK `091650` stages. The saved baseline failure is “math between map_value pointer and register with unbounded min value is not allowed”; earlier guest failures remain in CSV. Final guest execution uses historical image SHA-256 `7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`, LLVM 18.1.3 and plugin `836a42a9d38dd4cb8982e9f8f90a0d877a65140c0f3a5bb08be2e867f03bb37b`. Saved host regressions retain source stores, loop PHIs, extracted source types, idempotence and return-convention mismatch refusals; read-graph controls remove stale profiles, recheck changed bodies and exclude unknown declarations. Atomic exclusions are LLVM diagnostics only. Whole-image LLVM checks and unchanged CORE compilation are diagnostics. The archive explicitly reports CORE execution false, WK delta unmeasured and no separate whole-image load loop.

Commands, diagnostic failures and recorded identities remain in the extracts.
Missing identity fields remain unknown. Source inventories and artifact/ELF
classifications are build diagnostics. Selected identical log repetitions
retain occurrence counts and first/last source coordinates without their
full ordering. No saved success token establishes whole-image execution,
BusyBox, arbitrary interleavings or a semantic proof.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `ae317c9d`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
