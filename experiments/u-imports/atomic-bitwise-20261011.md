# Atomic bitwise retry and non-null caller checks

Raw: `results/u-atomic-bitwise-20261011/`; focused four-vCPU KVM, 1 GiB,
unchanged budgets. Canonical original Linux and L1 run separately.

| Rule | Functions newly admitted in focused control | Differential test |
|---|---|---|
| [Ordinary-memory bitwise CAS recovery](../../docs/idioms/atomic-retries.md) | `__acpi_release_global_lock`, stock and L1; 24→5 body slots, two globals, 8 processed | 4,096 sequential pairs and 32 four-CPU rounds (8,192 concurrent calls per arm); zero differences |
| Reject literal NULL at an existing non-null global memory contract | No admission gain; valid body retained, invalid caller rejects at 2: `arg#0 is expected to be non-NULL` | Same admitted valid body above |

[Six verifier verdicts/messages](atomic-bitwise-20261011-verdicts.csv),
[differential](atomic-bitwise-20261011-differential.csv),
[34 host controls](atomic-bitwise-20261011-host.csv),
[identities](atomic-bitwise-20261011-identities.csv),
[attempts](atomic-bitwise-20261011-attempts.csv).

WK `052645Z` reports this core body's original failure:
`The sequence of 8193 jumps is too complex.` Both focused baseline guests
reproduce it (81,930 processed). Stock also admits the literal-NULL caller,
which was **never executed**. Its memory check accepts NULL for nullable
contracts, but the later non-null check missed scalar zero's lack of a
nullable-pointer flag. L1 **ef7172974** adds that missing check; permissions
and limits are unchanged. Two upstream selftest cases are added; their harness
was not run. The KVM negative uses the canonical body's unchanged program BTF.

The executed comparison uses original canonical CAS IR and the admitted
compiled body on private ordinary four-byte objects, comparing return sums
and complete bytes. It is not live firmware execution or a general ordering
proof. New annotations: **0** (existing per-CPU total: **1**).
**WK's whole-image admission gain remains pending.** All raw output is compressed.
