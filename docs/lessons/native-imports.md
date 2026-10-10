# Native imports made compilation appear closure-complete

Cutting a source function’s callees into registered native calls lets one body compile while its actual implementation closure remains Linux machine code. Counts must not mistake that for all-eBPF completion.

## What happened

The [U archive](../history/2026-10-10-u-imports-rounds.md), sections CLOSURE-CUT, CUT-KFUNC-REGISTRATION and FINAL-CUT-AUTHORITY, records the 2026-10-04–05 direct-call cut, generated kfunc registrations and denied-target retries. The [two-pipeline history](../history/m2-busybox-two-pipeline-20261005.md) records 3,428 static native sites in 855 compiled objects and 266 in 140 admitted objects; these were not observed calls. The [native-route measurement archive](../history/m2-busybox-native-route-measurements.md) and [pre-end-state plan](../history/2026-10-06-implementation-before-end-state.md) record counted native dependencies and D_L. [4fc6ead1](https://github.com/eunomia-bpf/ebpfos/commit/4fc6ead1) removed the transitional design on 2026-10-06.

On October 1 [the clean tty status](https://github.com/eunomia-bpf/ebpfos/blob/d0015804/components/clean/tty/STATUS.md) reported Clang 18.1.3 host compilation of V1/V2 with 128/256-byte synchronous chunks at `results/tty-20261001/host-build.log`. Its `kernel-btf.raw` contained copy_from_iter but neither tty_emit nor iter_revert. The lane could not edit kernel source and required other lanes' services before loading; no guest execution was claimed. The status explicitly required terminal output processing for general tty equivalence. [74388c31](https://github.com/eunomia-bpf/ebpfos/commit/74388c31) removed these manual components that morning.

## Root cause

Inference: the function-local compiler metric and native-service availability answered a different question from complete compiled dependency admission. D_L could decrease while no complete kernel existed.

The tty body depended on runtime implementations absent from the measured substrate. Inference: host code emission tested the provider's syntax and backend forms, not availability or fidelity of its terminal and iterator effects. [Clean tty status](https://github.com/eunomia-bpf/ebpfos/blob/d0015804/components/clean/tty/STATUS.md).

## Options and trade-offs

Native imports retain known Linux implementations and cheaply unblock a prototype, but add registration/authority work, runtime dependency and cross-boundary overhead. Compiling the real callee closure is harder and exposes more idioms; typed BPF globals provide independent checks while real bodies still must load. That path fits P1–P4 and avoids native-call accounting as the product metric. Its performance requires actual compiled-call measurements.

Registering typed native emit/rewind services could unblock the old prototype, but moves output processing and iterator semantics into native implementation and adds boundary costs. Dropping rewind, partial output or terminal processing changes Linux behavior. Compiling those actual implementations exposes more source dependencies and verifier obligations, yet fits today's compiled runtime; a complete terminal service is not a single-instruction KOperation. Chunk size alone establishes no performance result. [Clean tty status](https://github.com/eunomia-bpf/ebpfos/blob/d0015804/components/clean/tty/STATUS.md), [design](../design.md).

## Decision and rule location

[Design Not part of the design](../design.md) removes native imports, registrations, counted calls and D_L. [Design Measurement](../design.md) reports own-body admission and closure-complete with no external native dependency.

## Notice it early

Follow every import to its actual body and count static sites separately from executed calls. An admitted root with a native callee is not a complete eBPF closure.

Resolve each required effect to its real implementation and configured image before reporting beyond host emission. Exercise partial writes, O_NONBLOCK, iterator rewind and output processing in the real guest. The historical record had none of those guest results. [Clean tty status](https://github.com/eunomia-bpf/ebpfos/blob/d0015804/components/clean/tty/STATUS.md).

## Related lessons

[per function compilation](per-function-compilation.md), [global verification attribution](global-verification-attribution.md), [transitional removal](transitional-removal.md).
