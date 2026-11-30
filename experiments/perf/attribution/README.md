# Application cost and sampled attribution

This family compares retained process/application workloads and samples kernel instruction pointers to explain measured work. Per-arm image receipts and host contention distinguish cohorts from source-level hypotheses.

[The report](analysis.md) records job1460's median paired fork/exec/key-value costs as1.168875/1.063190/1.052533,using ten alternating fork pairs and ten application cycles on its recorded pre-freeze image pair. Earlier jobs1301/1402 retain different image identities. Minimal-image diagnostics include91,268fork and90,836file-stat RIP observations; their unmatched Native input prevents a causal cost ratio for those profiles.

Run one current real KVM sampling diagnostic against an existing Native image:

```sh
python3 -m tools.eval.workloads.attribution --tree /workspaces/store/trees/edit-loop-native --image native --workload fork --out results/fork-profile-example --cpus 0-3 --pin-vcpus --samples 400 --interval 0.1 --delay 3
```

Sampling is instrumentation, so this command supplies diagnostic attribution rather than an uninstrumented application benchmark. Historical matched-pair records and raw paths remain in [analysis.md](analysis.md); the report names each fork-pairs table and corresponding image/host record. Retrieve the matching raw bundle to reanalyse a historical cohort; today's persistent tree is a separate input.
