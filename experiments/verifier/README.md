# Normal-verifier experiments

These studies retain normal-load diagnostics,entry ABI controls and actual load tiers. A successful trusted load is isolation evidence;it does not establish an ordinary verifier proof.

The historical [opaque-entry study](2026-11-02-vabi/analysis.md) attempts32original roots:the first BTF-prototype refusal disappears for all32,but0become verified and all32remain trusted. Its4focused controls change address-only verified entries0to2,while2read/write negative controls remain trusted. The separate16variadic roots remain trusted. Original raw data is `results/vabi-2026-11-02/`,with exact inputs in its [configuration](2026-11-02-vabi/config.json).

A current normal-load example uses the11retained headline program identities from jobs3084/3086/3087:latest answers3verified/8rejected,with all15historical diagnostic rows kept in [the table](../perf/realtime/scheduler-scopes-20261130/normal-verifier-results.csv). Reproduce the two-root HTTP ordinary-load diagnostic from job3086:

```sh
T=/workspaces/store/trees/edit-loop-native
python3 -m tools.aot.export --files "$T/raw/nginx-http-component-20261128/package/files.json" --driver "$T/inputs/exporter/image_export" --kernel-image "$T/inputs/native.bzImage" --run results/normal-load-example/raw --output results/normal-load-example/verdicts --native "$T/inputs/native.vmlinux" --objtool "$T/build/tools/objtool/objtool" --config "$T/build/.config" --source-config "$T/build/.config" --verify-only --memory-mib 2048 --cpus 4 --load-jobs 0
```

The retained prepared map,objects and frozen image must be available. This diagnostic publishes nothing and performs no trusted retry. Original headline diagnostics live under `$T/raw/headline-normal-verifier-20261130`;the historical ABI study remains a distinct cohort.
