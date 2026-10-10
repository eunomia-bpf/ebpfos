# Native import scalar typedef evidence (2026-10-02)

The same-build object DWARF resolves the `u64 *` direct pointee of
`dev_lstats_read` through `u64 → __u64 → unsigned long long` in both
`drivers/net/dummy.o` and `drivers/net/loopback.o`. The planner records
`scalar_typedef_match` on its local and combined handle imports. The five
aggregate pointer pairs still match; two `void *` pairs have no pointee
layout. The one-hop nested target counts are unchanged.

The audit compares complete printed typedef chains ending in built-in scalar
types. A fixture with `count_t` resolving to `int` in the consumer and
`long int` in the provider produced `scalar_typedef_mismatch`. Raw reports
and dumps: `results/p-typedef-layout-20261002/`. This is static type evidence,
not pointer provenance, lifetime, callable admission or guest execution.
The four cuts and 337-candidate coverage screen are unchanged.
