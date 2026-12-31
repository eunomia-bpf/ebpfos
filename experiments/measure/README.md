# Configured-image measurement

This family records six definition-based quantities: configured definitions, compiled definitions, eBPF placement from boot, verified definitions, live-replaceable definitions and native definitions. The same inventory and cohort identify every number.

The isolation publication for c6426300d8 records **31,692 / 31,692 / 31,691 / 20,980 / 29,094 / 1**, in that order. [The complete report](rungs/04-isolation/2026-11-20/analysis.md) retains image observations, boot output comparisons and live transactions; [verification rows](rungs/04-isolation/2026-11-20/stages/verification.csv) include census1802. Actual body tiers remain distinct: trusted bodies underwent no ordinary verifier proof. Placement from boot is not an invocation witness for every body. Across all four configurations, every configured C function compiles to eBPF; the single `native` entry is the internal `wbnoinvd` wrapper (`bpf_ebpfos_x86_wbnoinvd`), whose x86 JIT emitter returns `-EOPNOTSUPP` (surfaced as `-524` / `-ENOTSUPP`) when the test CPU lacks `X86_FEATURE_WBNOINVD`.

The later `04-isolation` verification census on `ebpfos/v7.1.8@f736aeb034` (pinned in PR `#286` / `ffc38bca6b`) records **31,692 / 31,692 / 31,691 / 24,362 / 29,094 / 1** — **76.9%** of all 31,692 functions and **80.6%** of the 30,226 functions completing within verifier budgets, with 3,588 classified refusals led by unknown pointer origin (1,756). See [the 2026-12-26 census report](rungs/04-isolation/2026-12-26/analysis.md) and [summary.json](rungs/04-isolation/2026-12-26/summary.json); `v0.1.0` keeps the frozen `2026-11-20` baseline image above.

Reproduce publication of the retained measurement without rerunning stages:

```sh
python3 -m tools.eval measure --republish /workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z --out results/measurement-example
```

For a fresh measurement the existing runner accepts `--config`, `--raw` and `--out`; the report's [configuration](rungs/04-isolation/2026-11-20/config.json) records its complete original inputs. Reproduction requires matching source inventory, manifests, image pair and transaction receipts. The original raw directory is `/workspaces/store/trees/edit-loop-native/raw/measure-20261120T201822Z` on the producing system. Missing historical observations remain unknown rather than being inferred from current images.
