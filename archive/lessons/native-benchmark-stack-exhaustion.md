# Large native benchmark arrays exhausted the process stack

A benchmark can crash before its first observation because large automatic arrays exceed the native process stack. This is a userspace runner failure, separate from the stock BPF stack rules.

## What happened

The June 29 [bulk compile refresh](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-29-w4-bulk-compile-release-refresh.md) states that the previous native compile attempt crashed at function entry due to a multi-megabyte stack frame in `experiments/legacy_oracle/namei_ext_w1_oracle.c`. The repair moved the large source and entry arrays off the stack in policy, native and FUSE paths and zeroed them explicitly. The follow-up native run retained 20 compile rows and 400 matching outputs at `results/phase1/20260629T-w4-ccache-bulk-native-compile-release-v2/w4-ccache-bulk-native-compile.jsonl`. This historical modified-kernel workload run does not establish current compiler admission.

## Root cause

The native runner put workload-size scratch arrays in automatic storage. The report directly attributes the entry crash to the resulting large frame.

## Options and trade-offs

Smaller arrays reduce coverage. Enlarging the native stack can make a diagnostic run but leaves workload growth fragile; it is unrelated to raising verifier limits. Heap or static runner storage avoids the frame at modest implementation effort. Static storage requires explicit initialization and can be inappropriate for concurrent or recursive use; per-run allocation provides ownership at allocation cost. Neither changes Linux semantics or proves product speed.

## Decision and rule location

The historical repair used storage outside the stack with explicit zeroing. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution claims and unchanged verifier semantics; [design Measurement](../../docs/design.md) keeps native execution separate as an oracle. These workload arrays are retired, not a current runtime storage design.

## Notice it early

Inspect native frame size when increasing corpus capacity. A crash at function entry with no output is a runner failure until diagnosed; do not record it as an application or BPF rejection.
