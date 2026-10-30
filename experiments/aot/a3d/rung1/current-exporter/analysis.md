# Build the current exporter before ladder verification

## Question

Does the ladder use the production loader's published source-context handling, rather than an older executable with the same path?

## Setup

The complete refreshed rung 1 input set is `/workspaces/IMAGE-inputs/01-minimal-matched/full-prepared-native-bindings`. The original Linux 7.1.8 native build 24 remains the guest, native object and source-layout reference. The full export after the native assembly binding fix used an exporter built at 17:49. That binary predates the source-context change published in `cac1aee117a` at 20:04.

The existing `tools.aot.build_export` rebuilds the production `runtime/aot/image_export.c`, which includes the shared component loader, against the current shared userspace SDK. The focused KVM control uses the original failing retained input and native guest, with its existing compiler frame metadata and constants. It loads and exports the body; it does not execute the RCU operation.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Complete export with older executable | The verified rejection correctly receives a trusted retry. That older retry still supplies a tracing target, so the verifier rejects the sensitive tracing-hook target. | `results/measure-supplied-minimal-matched-20261030/01-minimal-native-bindings-verification-kvm/run/export.stderr.gz` |
| Existing source-context unit | Verified source retains its target and prototype; the trusted build-only caller defers binding to publication. | `results/rung1-minimal/current-exporter-context-unit.log` |
| Recipe stage and source-context units | The declared exporter build follows retained packaging and precedes verification, without repeating source compilation. | `results/rung1-minimal/current-exporter-stage-unit.log` |
| Declared exporter build | Existing builder completes against the shared SDK. | `results/measure-supplied-minimal-matched-20261030/01-minimal-exporter-status.json` |
| Rebuilt executable in KVM | The original rejected input loads in the trusted tier, JITs and exports through the declared production driver. | `results/rung1-minimal/current-exporter-stage-context-kvm` |

## Change

Every ladder recipe now declares the existing exporter build before verification. The supplied recipe reuses the completed source packages and constants, then uses that driver. The earlier executable is preserved as `image_export-before-context`; the focused tested executable is retained as `image_export-source-context` in the same reusable input directory. No second loader implementation or new admission rule was added.

The source fix already present in the loader clears the unused native target only for trusted component reachability callers. Ordinary verified loads retain their context checking, and live publication checks its actual target through the existing link path. Rebuilding integrates that existing generic behavior; no kernel, compiler or source-cohort change is needed.

## Limits

The KVM control establishes real trusted JIT emission and export, not execution of the original RCU path. The whole-source export has restarted with the rebuilt driver and the same prepared input set. Full-rung linking and native/AOT BusyBox and virtio output comparison remain open. Completed recipe stages retain their usual resume behavior; this change does not add source watching, identity gates or another pipeline. MEASURE owns coverage and whole-image accounting.

## Conclusion

An executable path did not pick up the loader's later source fix. The ladder now includes its existing build step explicitly, and the actual previously rejected input exports with the resulting driver. Full-rung boot acceptance remains pending.
