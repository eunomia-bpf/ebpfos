# Native callback effects

Raw: `results/sc-native-callback-effects-20261013/` (compressed, retained).
[Key CSV](native-callback-effects-20261013.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain addressable-memory effects from the selected image's complete native bodies | 0 originals measured; on the five-hub target-closure path, next WK pending | 22 effect/refusal controls pass. Existing shared callback controls close ten fields after removing three imported false writers; `llvm-diff` finds no instruction/attribute changes. No KVM execution. |

| Hub | CORE roots | Whole-image originals | BusyBox roots | WK compiled blockers, including auxiliaries |
|---|---:|---:|---:|---:|
| `ktime_get_real_ts64` | 1586 | 14974 | 845 | 13271 |
| `fwnode_property_read_int_array` | 1584 | 14978 | 843 | 13275 |
| `fwnode_get_next_child_node` | 1584 | 14974 | 843 | 13270 |
| `do_swap` | 1584 | 14973 | 843 | 13272 |
| `dr_node_release` | 1584 | 14969 | 843 | 13277 |

Ranking reads completed WK `212637` in place; reach overlaps and is not a gain.
Saved active `025513` has 373 IRQ-disable, 454 IRQ-enable and seven CR4-read
opaque write sites eligible for this rule; **834 is a projection**, not a
whole-image measurement. Other unattributed writes, devres callback parameters
and sorting input flows remain open. No authority, prototype, LLVM ordering,
verifier rule, budget, registration or KOperation changes. P owns bulk registration.

Both existing NativeSet/static-call suites pass. Initial declaration-metadata
syntax fails in a host control; its corrected form passes. A copied diagnostic
driver lacks execute mode; after repair it refuses a nonleaf callback unit,
so no execution differential follows. Failures remain raw; no replacement
callee or new per-hub fixture is supplied. The deferred CPU-read prototype's
[earlier evidence/CSV](STOCK-CPU-20261013.md) is recorded separately and its
implementation is excluded from this step.
