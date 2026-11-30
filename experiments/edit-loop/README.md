# Incremental compilation and image binding

This family measures reuse of compiler outputs across source and image-layout changes. The per-CPU study retains symbolic coordinates until image binding, so the same lowered code can use the current Native layout.

[Qualification job142 and image job144](percpu-binding/analysis.md) record seven unchanged-layout unit comparisons and a complete minimal-system run. Job144's boot target takes 5,654 seconds; final body comparison takes 29 seconds. Both guests reach userspace with launch, BusyBox and virtio return codes 0; three output comparisons and both stderr comparisons match. A separate final-image instruction inventory records differences in 113 functions / 411 entries and preserves them as observations, not whole-kernel equivalence.

Reproduce one retained-image body comparison through the existing make target:

```sh
make -f tools/aot/tree.mk T=/workspaces/store/trees/edit-loop-native RAW=/workspaces/store/trees/edit-loop-native/raw percpu-bodies
```

This is a host comparison of existing images and recorded feature inputs; it is not a fresh boot. [config.json](percpu-binding/config.json) identifies the original image, qualification and comparison records. Original raw data includes `/workspaces/store/trees/edit-loop-native/raw/percpu-body-comparison`, `raw/steps-percpu-minimal-bound-image` and `raw/measure-20261109T101613Z/boot`. Historical matched outputs retain their kernel and layout identities independently of today's tree.
