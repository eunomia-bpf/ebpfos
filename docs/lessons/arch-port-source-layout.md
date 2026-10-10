# A separate eBPF architecture grew a second kernel type environment

Compiling unchanged subsystem C against a new architecture avoids x86 assembly but changes its configured header, type and machine-effect environment. A small initial shim can become a growing port, and emitted layouts still need to describe the original live Linux objects.

## What happened

On 2026-10-01 [a3355f02](https://github.com/eunomia-bpf/ebpfos/commit/a3355f02) chose an `ebpf` architecture using generic headers and typed native services. The [whole contemporary algorithm](https://github.com/eunomia-bpf/ebpfos/blob/b186a217/docs/algorithm.md#front-end-separate-ebpf-arch-versus-x86-kbuild-ir), written October 1 and retained through October 6, records rounds 0–4 emitting 0/139 broad candidates. Fixes moved first errors through sparse memory/preemption, TLB/static keys and uprobes to page-table and module architecture types. The same report preserves narrower unchanged-source method successes; 0/139 is not a claim that the port never worked.

Normal x86 Kbuild produced IR for all 51 source units and later emitted 39/139 objects, but those loader attempts reached zero verifier programs: 34 missing extern BTF, three native extern sections, one missing program type and one missing program. [369b8a7b](https://github.com/eunomia-bpf/ebpfos/commit/369b8a7b) required comparing front ends by verified coverage. The historical report cites the P rounds (`c481125`, `4e0a7ba`), and its narrow atomic execution separately cites `results/p-kop-20261001/round-4/`; that atomic control does not validate the other assembly forms or the broad screen.

## Root cause

The recorded failure was a growing architecture-header/type surface. Inference: removing assembly from the frontend traded instruction lifting for maintaining a second configured kernel environment; source text equality alone did not establish layout or effect fidelity.

## Options and trade-offs

A separate architecture can emit selected code cheaply but requires complete headers, original storage contracts and faithful effects. Normal configured Kbuild retains source layouts and native oracle semantics, while requiring generic MC lifting of x86 instructions, constraints and sections. Neither route's emission count establishes stock acceptance, execution or speed. Names, layout guesses or hand services would reduce effort at the expense of fidelity and coverage. Today's [design Compilation](../design.md) uses the complete configured native build, C++ LLVM/MC lowering and compiled callees; single-instruction KOperations cover machine operations, not native subsystem services. Complete lifting costs compiler work but avoids maintaining an alternate subsystem implementation.

## Decision and rule location

[Design Compilation and Not part of the design](../design.md) own the configured-source compiler path and removal of native coexistence. [AGENTS.md](../../AGENTS.md) requires faithful Linux compilation and actual admission/execution evidence. The historical preference was conditional on measurements; today's rule does not revive that port or count its narrow demonstrations as end-state closure.

## Notice it early

Compare actual field layouts, calling interfaces and machine effects with the configured native build. Track compiler, loader, verifier and execution outcomes separately on the same candidates; a moving header error or more emitted objects is not a completed replacement.
