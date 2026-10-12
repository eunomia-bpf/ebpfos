# Copy nullability

Raw: `results/v-copy-nullability-20261012/`; [key CSV](COPY-NULLABILITY-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Retain the terminating nullable trusted-argument diagnostic | 0; reporting repair only | Two host diagnostic controls; exact real-KVM receipt replay, no new execution |

The actual nofault receipt from `wk-hubs-20261012T121333212466Z`, reused by [WK’s current scope/CSV](../../docs/history/wk-runs/wk-hubs-20261012T152042543474Z.md), rejects instruction 36: `Possibly NULL pointer passed to trusted arg0`. Its 20,094-byte log is not saturated (8,388,608-byte capacity). Source is `rdonly_mem_or_null`; the task-counter store already passed. The parser now reports pointer provenance instead of `no_diagnostic`, with unchanged verdict. This older image `5685a9928bbe` has no checked MOV-window consumer; the separate `b50432c09d3a` candidate reaches jump complexity after those consumers. U owns nullability inference and field phases; V applies the resulting checked contracts without fabricating non-null copy inputs or losing zero-length NULL behavior. The later user-copy runtime-clamp refusal remains separate.
