# A workload-label replacement changed a C++ library identifier

A mechanical text replacement meant to rename a measured workload also changed `std::uniform_int_distribution` into an unavailable library name. The fixture failed to build before KVM, so treating the attempt as a timing sample would erase a real preparation failure. [Analysis](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/analysis.md).

## What happened

On 2026-10-10 [fb0a629d](https://github.com/eunomia-bpf/ebpfos/commit/fb0a629d3c0c3b42d1509d0285461f4ad7925518) published two separate attempts. The first host build reported nonexistent `std::hot0_int_distribution`, returned 1 and never started KVM. Its six actual source files and compiler failure remain compressed under `results/proto-native-dispatch-hot-position-20261010/`. Restoring the library identifier allowed `results/proto-native-dispatch-hot-position-20261010-retry/` to run 4,848 matching native batches in KVM. Neither attempt loaded BPF. [Attempt CSV](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/attempts.csv), [analysis and toolchain](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/analysis.md).

## Root cause

The replacement matched the workload word inside an unrelated C++ identifier. Inference: the edit treated all matching text as the same semantic name. The compiler failure establishes the resulting invalid source; it does not establish an executed semantic regression. [Retained attempts](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/analysis.md).

## Options and trade-offs

Global text substitution is cheap but crosses identifier boundaries. Editing the specific labels and selector construction takes slightly more effort and leaves library code intact; an AST rename is useful for broad symbol changes but unnecessary for these few fixture labels. A host build catches this particular defect before guest time is spent. It supplies no verifier acceptance, Linux fidelity or performance result; those remain separate obligations under [the design](../../docs/design.md). Repair the fixture rather than changing product semantics or replacing failed evidence with retry output.

## Decision and rule location

Keep the failed build and successful retry distinct, using the actual restored library identifier. The [analysis and attempt extract](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/analysis.md) record that repair; [AGENTS.md Execution evidence](../../AGENTS.md) owns truthful run accounting. No new product check or architecture rule is needed.

## Notice it early

Inspect every changed identifier and build the actual frozen fixture before launching KVM. Record whether the guest started and leave execution fields empty for a host-only failure, as the [attempt CSV](../../experiments/proto/archive/dispatch/native-dispatch-hot-position/attempts.csv) does here.

## Related lessons

[Target paths and relative timing](px2-native-dispatch-hot-position.md), [POSIX name collision](prototype-posix-link-name-collision.md), [regex IR census](regex-ir-census.md), [actual failed-source retention](failed-producer-object-retention.md).
