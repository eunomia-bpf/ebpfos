# BTF did not accept a pointer to a DATASEC

A BTF DATASEC records storage layout; it cannot simply be used as the pointee type of a producer contract on the recorded stock kernel.

## What happened

On 2026-10-09 [a6bd9913](https://github.com/eunomia-bpf/ebpfos/commit/a6bd9913) and [the per-CPU control](../history/idioms/per-cpu-pointers.md) record acceptance of the original 236-variable, 159,040-byte DATASEC and rejection of its pointer prototype: `Invalid type_id`, BTF load `EINVAL`. Source control: [control.cpp](../../tests/percpu-section-base/control.cpp); raw `results/u-percpu-base-20261009.tar.gz`. These are load controls, not typed-base execution.

## Root cause

The BTF pointer target contract differs from a DATASEC storage inventory. Inference: a useful section extent was mistaken for a valid stock pointer type.

## Options and trade-offs

A direct DATASEC pointer would cheaply describe the whole section, but this stock kernel rejects it before program verification. A same-layout record might supply legal BTF, yet does not prove the actual address producer, CPU context or write authority. Verifier changes and copied per-variable areas violate the chosen constraints. A sound stock contract over unchanged areas fits P3/P4 but is still unresolved; no performance or execution result follows.

## Decision and rule location

[Per-CPU idiom Open/control](../history/idioms/per-cpu-pointers.md) retains the failure explicitly; [CONTRIBUTING.md](../../CONTRIBUTING.md) prohibits weakening verification.

## Notice it early

Load the exact BTF producer prototype before implementing consumers. Separate BTF validation, program admission and execution.

## Related lessons

[percpu delta](percpu-delta.md), [percpu instance arrays](percpu-instance-arrays.md), [typed memory model](typed-memory-model.md).

## A section alias must not overlap its members in DATASEC

The [October 11 typed-area control/CSVs](../archive/experiments/u-imports/percpu-area-20261011.md),
raw `results/u-percpu-area-20261011/`, found that adding a full-size alias
alongside the original DATASEC entries violates stock non-overlap validation.
The repair describes storage once and retains the source variable types and
offsets as members of a BTF struct. A zero-storage linker alias supplies the
real template address; ELF validation refuses `this_cpu_off` as that alias.
Stock selection plus exact field authority admits the read and write;
six required negative cases reject, including NULL-reload destinations.
One GS ADD selects the real area; 1,024 private-field records match separate
native Linux. No pointer-to-DATASEC, copied storage, annotation or validator
relaxation is used. This producer control does not migrate compiler consumers
or establish canonical admission. Enable its metadata only when consumers
and writer tables migrate together.
