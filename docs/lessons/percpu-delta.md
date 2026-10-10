# this_cpu_off was a delta, not a typed section base

Reading the CPU’s offset does not return a writable pointer to its per-CPU area. Treating the delta as a base changes both the machine address and the verifier’s bounds claim.

## What happened

The 2026-10-09 [per-CPU control](../idioms/per-cpu-pointers.md), raw `results/u-percpu-base-20261009.tar.gz`, admits an eight-byte `this_cpu_off` slot read as `rdonly_mem(sz=8)` and reports the loaded delta as scalar. Writes reject with `cannot write into rdonly_mem`; dereferencing the delta rejects `invalid mem access scalar`. [a6bd9913](https://github.com/eunomia-bpf/ebpfos/commit/a6bd9913) records the retirement and audit.

## Root cause

Linux’s actual base is `__per_cpu_start + delta`. A returned-memory bound starts at the returned address, so relabeling a relocation delta as that address would be unsound; the idiom source audit records this distinction.

## Options and trade-offs

Relabeling a scalar or casting it is cheap but supplies no provenance. Returning bounded memory from a genuine producer could support stock access, but must retain template origin, CPU and lifetime facts. Original areas avoid copies and fit P4/P6; the producer contract needs more proof work. Neither a read-only slot nor successful scalar arithmetic grants field writes.

## Decision and rule location

[Per-CPU idiom](../idioms/per-cpu-pointers.md) states the delta/origin and capability obligations; [design P3/P4](../design.md) requires static safety and unchanged addresses.

## Notice it early

Check whether a machine result is an address, offset or slot containing another pointer. Test the producer’s stock pointer kind and extent before following it.

## Related lessons

[btf datasec pointer](btf-datasec-pointer.md), [loaded pointer is scalar](loaded-pointer-is-scalar.md), [execution context](execution-context.md).
