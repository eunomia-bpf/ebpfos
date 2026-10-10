# A copied object's address was not the original Linux address

Moving an object's bytes preserves neither its numeric address nor operations that interpret that address. A cast accepted by the verifier can still select the wrong physical page.

## What happened

The 2026-09-17 [3274b3f9](https://github.com/eunomia-bpf/ebpfos/commit/3274b3f9) diagnosed `__pa()` using a host ARRAY-map copy address where the source expected a Linux virtual address. Constant folding exceeded `BPF_MAX_VAR_OFF`; casting advanced verification but reconstructed an arena address with different bits (`results/upstream-jit-castprobe-kvm-20260917/`). [53d969da](https://github.com/eunomia-bpf/ebpfos/commit/53d969da) disproved a bounded-addend repair, and [38b4eca4](https://github.com/eunomia-bpf/ebpfos/commit/38b4eca4) showed a truncating MOV32 changed the register type, not correct 64-bit semantics.

On 09-18 [99f56d8b](https://github.com/eunomia-bpf/ebpfos/commit/99f56d8b) corrected the claim that a symbol-address immediate fixed the value: unrelated `0x1234` reached the same frontier, and the shared body had 27 callers. [cdee0a09](https://github.com/eunomia-bpf/ebpfos/commit/cdee0a09) computed the wrong physical address produced by an arena cast. The shared pointer-result stub later returned an arena word ([f15ce972](https://github.com/eunomia-bpf/ebpfos/commit/f15ce972)); [b6ea90bc](https://github.com/eunomia-bpf/ebpfos/commit/b6ea90bc) explicitly retained its unresolved per-object identity gap. Raw paths include `results/exp-anyconst-kvm-20260918/` and `results/upstream-jit-arenaret-kvm-20260918/`.

## Root cause

The old runtime used several address representations: original kernel VA, map-copy VA and arena user VA. A shared stub collapsed different objects into one value. Register-class acceptance could not distinguish them.

## Options and trade-offs

Copying into maps simplifies loading but changes address arithmetic and shared-object identity. Baking one address into a shared body miscompiles other callers. Arena casts simplify stock admission but do not prove the required object or Linux address semantics. Keeping objects in place and carrying typed origins requires compiler and lifetime work, preserves aliasing and avoids per-call copying, and fits today's design. A diagnostic type-only patch is useful for diagnosis, never a delivered fix or performance result.

## Decision and rule location

[Design Components, data and versions](../design.md) keeps one in-place memory; P3/P4 and [AGENTS.md](../../AGENTS.md) require faithful typed access. The copied-address route is retired; typed address arithmetic remains a compiler obligation.

## Notice it early

Compare actual numeric values and source results for two different objects, both `__pa()` arms, pointer equality and dereferences. Passing with an unrelated constant identifies a type experiment, not a semantic fix.

## Related lessons

[Copy-in staging](copy-in-staging.md), [pointer round-trip origin](pointer-roundtrip-origin.md), [arena address representation](arena-free-representation.md).
