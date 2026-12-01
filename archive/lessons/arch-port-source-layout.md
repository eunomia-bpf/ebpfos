# A separate eBPF architecture grew a second kernel type environment

Compiling unchanged subsystem C against a new architecture avoids x86 assembly but changes its configured header, type and machine-effect environment. A small initial shim can become a growing port, and emitted layouts still need to describe the original live Linux objects.

## What happened

On 2026-10-01 [a3355f02](https://github.com/eunomia-bpf/ebpfos/commit/a3355f02) chose an `ebpf` architecture using generic headers and typed native services. The [whole contemporary algorithm](https://github.com/eunomia-bpf/ebpfos/blob/b186a217/docs/algorithm.md#front-end-separate-ebpf-arch-versus-x86-kbuild-ir), written October 1 and retained through October 6, records rounds 0–4 emitting 0/139 broad candidates. Fixes moved first errors through sparse memory/preemption, TLB/static keys and uprobes to page-table and module architecture types. The same report preserves narrower unchanged-source method successes; 0/139 is not a claim that the port never worked.

Normal x86 Kbuild produced IR for all 51 source units and later emitted 39/139 objects, but those loader attempts reached zero verifier programs: 34 missing extern BTF, three native extern sections, one missing program type and one missing program. [369b8a7b](https://github.com/eunomia-bpf/ebpfos/commit/369b8a7b) required comparing front ends by verified coverage. The historical report cites the P rounds (`c481125`, `4e0a7ba`), and its narrow atomic execution separately cites `results/p-kop-20261001/round-4/`; that atomic control does not validate the other assembly forms or the broad screen.

The earlier October 1 [whole Z pipe report](https://github.com/eunomia-bpf/ebpfos/blob/78830a96/experiments/z-componentizer/README.md) explicitly lists borrowed x86 `bounds.h`, `rq-offsets.h` and `timeconst.h` as remaining BPF-architecture dependencies. [05061ea9's whole eventfd report](https://github.com/eunomia-bpf/ebpfos/blob/05061ea9/experiments/z-componentizer/README.md) then generated bounds and scheduler offsets from BPF-target pinned kernel C, and time constants from the pinned timeconst.bc; `results/z-eventfd-arch-final-20261001/` used no x86-generated headers. The next [8e316fd6 report](https://github.com/eunomia-bpf/ebpfos/blob/8e316fd6/experiments/z-componentizer/README.md) still found eventfd_ctx 40 bytes on x86 versus 48 on that BPF configuration, and file 160 versus 168. Generating internally consistent headers repaired mixed architecture inputs; it did not restore native layout identity or establish admission.

## Root cause

The recorded failure was a growing architecture-header/type surface. Inference: removing assembly from the frontend traded instruction lifting for maintaining a second configured kernel environment; source text equality alone did not establish layout or effect fidelity.

Inference from the [early dependency list](https://github.com/eunomia-bpf/ebpfos/blob/78830a96/experiments/z-componentizer/README.md) and [later layout report](https://github.com/eunomia-bpf/ebpfos/blob/8e316fd6/experiments/z-componentizer/README.md): both the generated include files and the selected configuration contribute to actual types and constants. Retargeting C while borrowing source-architecture generated values can therefore describe neither one complete configured environment nor a demonstrated live-object ABI.

## Options and trade-offs

A separate architecture can emit selected code cheaply but requires complete headers, original storage contracts and faithful effects. Normal configured Kbuild retains source layouts and native oracle semantics, while requiring generic MC lifting of x86 instructions, constraints and sections. Neither route's emission count establishes stock acceptance, execution or speed. Names, layout guesses or hand services would reduce effort at the expense of fidelity and coverage. Today's [design Compilation](../../docs/design.md) uses the complete configured native build, C++ LLVM/MC lowering and compiled callees; single-instruction KOperations cover machine operations, not native subsystem services. Complete lifting costs compiler work but avoids maintaining an alternate subsystem implementation.

Borrowing generated files saves bootstrap work but leaves unproved architecture constants in unchanged-source compilation. Regenerating from pinned inputs costs a small arch build and avoids that mix; the measured layout differences still require faithful field migration in the retired route. Keeping the configured native build avoids the alternate layout but requires actual instruction lowering. These are frontend/build trade-offs; neither byte size nor successful IR verification measures verifier gain or runtime performance. [Whole regeneration record](https://github.com/eunomia-bpf/ebpfos/blob/05061ea9/experiments/z-componentizer/README.md), [whole layout record](https://github.com/eunomia-bpf/ebpfos/blob/8e316fd6/experiments/z-componentizer/README.md).

## Decision and rule location

[Design Compilation and Not part of the design](../../docs/design.md) own the configured-source compiler path and removal of native coexistence. [CONTRIBUTING.md](../../CONTRIBUTING.md) requires faithful Linux compilation and actual admission/execution evidence. The historical preference was conditional on measurements; today's rule does not revive that port or count its narrow demonstrations as end-state closure.

## Notice it early

Compare actual field layouts, calling interfaces and machine effects with the configured native build. Track compiler, loader, verifier and execution outcomes separately on the same candidates; a moving header error or more emitted objects is not a completed replacement.

Read dependency files for generated headers as well as handwritten overlays. Compare their producing target/configuration with the consuming translation unit, then compare actual owned and foreign layouts. Passing opt verification only checks IR well-formedness. [Whole early Z report](https://github.com/eunomia-bpf/ebpfos/blob/78830a96/experiments/z-componentizer/README.md).
