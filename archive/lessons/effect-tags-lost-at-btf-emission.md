# The runtime BTF retained a function signature but lost its effect tags

Rebuilding with generated wrappers can preserve BTF function signatures while dropping source acquire/release tags and parameter names. A consumer of only final-image BTF then loses source scope information without an instruction change.

## What happened

On 2026-10-06, 2588850f compared pinned 9acfc86b3 source BTF with its instrumented runtime: two raw-spinlock acquire/release pairs became zero. The C++ generator reconciled source tags with a unique actual runtime FUNC, complete matching prototype and struct layout; parameter spelling could differ for the sole pointer. Final output again contained two pairs/four IDs, byte-matching generated definitions. Carrying tags on wrapper declarations alone still did not retain them in final BTF. Admission/composition were pending, not gains. Raw: results/u-tagged-btf-fix-20261006.tar.gz. [Whole effect reconciliation report](https://github.com/eunomia-bpf/ebpfos/blob/2588850f/archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/2588850f).

## Root cause

The complete reconciliation report identifies effect metadata lost during native BTF encoding. The precise encoder cause was not established; blaming a specific producer routine would be inference beyond that record. [Whole effect reconciliation report](https://github.com/eunomia-bpf/ebpfos/blob/2588850f/archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/2588850f).

## Options and trade-offs

Using source tags only after checking the real runtime shape recovers descriptive scope facts at analysis effort. Blindly copying tags across changed prototypes/layouts misstates contracts. Relying on final signatures alone hides missing effects. The native wrapper mechanism is retired today; compiled scope code and exact metadata must preserve source effects and pass stock checks. No measured performance or admission benefit followed. [Whole effect reconciliation report](https://github.com/eunomia-bpf/ebpfos/blob/2588850f/archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/2588850f).

## Decision and rule location

The historical generator checked actual runtime compatibility before carrying source tags. [Design Compilation and locking effects](../../docs/design.md), [global scope effects](global-scope-effects.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own faithful source scopes and unchanged verification. General compiled scope closure remains **open**. [Whole effect reconciliation report](https://github.com/eunomia-bpf/ebpfos/blob/2588850f/archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/2588850f).

## Notice it early

Compare source and emitted FUNC tags/parameter references after wrapper generation and final encoding. Check prototypes and layouts independently before reusing a source annotation. [Whole effect reconciliation report](https://github.com/eunomia-bpf/ebpfos/blob/2588850f/archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/2588850f).
