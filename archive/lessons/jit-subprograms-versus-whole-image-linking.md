# jit_subprogs did not link separately verified programs into one kernel image

The stock JIT's subprogram passes resolve calls inside one verifier-approved load. They do not provide an operation that merges independently loaded programs into an aggregate image with arbitrary returning calls and replacement lifetimes.

## What happened

The 2026-10-01 core-design study at gitlink 2400d1dfff70 inspected jit_subprogs, pseudo calls, tail calls and freplace. It found each local subprogram receives its own JIT allocation/pass within one verifier environment; an aggregate linker was explicitly an unbuilt assumption. Tail calls transferred without normal return, and freplace remained target-specific replacement. No aggregate-linker execution or latency was measured. The era's execution-model study at dfec4419af13 corroborated the mechanisms; historical runtime dispatch supplied a different route. [Whole pinned core study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/core-design.md), [whole execution-model study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/execution-model.md).

## Root cause

The source studies distinguish a within-load relocation mechanism from a cross-load linker. Inference: successful native call resolution within a load was at risk of being generalized to independent units. [Whole pinned core study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/core-design.md), [whole execution-model study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/execution-model.md).

## Options and trade-offs

One load carries actual callee bodies and normal calls but can duplicate members across entries or enlarge proof work. Independent loads permit separate admission, while stock tail calls/freplace have specific transfer/update constraints. A generic compiled linker/runtime must preserve actual typed call edges and lifetimes and requires implementation plus KVM evidence. Relinking native images or inventing a private JIT/cache is excluded today. Call shape alone establishes no speed advantage. [Whole pinned core study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/core-design.md), [whole execution-model study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/execution-model.md).

## Decision and rule location

The historical design labeled aggregate linking unproved and used package dispatch. [Design Compilation, Loading and linking and compiled runtime](../../docs/design.md) owns actual compiled calls; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids a project JIT/code cache. Complete compiled cross-component calling remains **open**. [Whole pinned core study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/core-design.md), [whole execution-model study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/execution-model.md).

## Notice it early

Identify which verifier environment owns the callee and whether its actual body was loaded. Separate local pseudo-call linking, one-way tail transfers, targeted replacement and independently callable exports. [Whole pinned core study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/core-design.md), [whole execution-model study](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/docs/execution-model.md).
