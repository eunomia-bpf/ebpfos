# Native imports made compilation appear closure-complete

Cutting a source function’s callees into registered native calls lets one body compile while its actual implementation closure remains Linux machine code. Counts must not mistake that for all-eBPF completion.

## What happened

The [U archive](../history/2026-10-10-u-imports-rounds.md), sections CLOSURE-CUT, CUT-KFUNC-REGISTRATION and FINAL-CUT-AUTHORITY, records the 2026-10-04–05 direct-call cut, generated kfunc registrations and denied-target retries. The [two-pipeline history](../history/m2-busybox-two-pipeline-20261005.md) records 3,428 static native sites in 855 compiled objects and 266 in 140 admitted objects; these were not observed calls. The [native-route measurement archive](../history/m2-busybox-native-route-measurements.md) and [pre-end-state plan](../history/2026-10-06-implementation-before-end-state.md) record counted native dependencies and D_L. [4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) removed the transitional design on 2026-10-06.

## Root cause

Inference: the function-local compiler metric and native-service availability answered a different question from complete compiled dependency admission. D_L could decrease while no complete kernel existed.

## Options and trade-offs

Native imports retain known Linux implementations and cheaply unblock a prototype, but add registration/authority work, runtime dependency and cross-boundary overhead. Compiling the real callee closure is harder and exposes more idioms; typed BPF globals provide independent checks while real bodies still must load. That path fits P1–P4 and avoids native-call accounting as the product metric. Its performance requires actual compiled-call measurements.

## Decision and rule location

[Design Not part of the design](../design.md) removes native imports, registrations, counted calls and D_L. [Design Measurement](../design.md) reports own-body admission and closure-complete with no external native dependency.

## Notice it early

Follow every import to its actual body and count static sites separately from executed calls. An admitted root with a native callee is not a complete eBPF closure.

## Related lessons

[per function compilation](per-function-compilation.md), [global verification attribution](global-verification-attribution.md), [transitional removal](transitional-removal.md).
