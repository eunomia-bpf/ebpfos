# Aligned copy bases did not align a backward word access

The old memory provider checked the source and destination base addresses, then promised eight-byte alignment for backward word accesses at `length - 8`. A nonmultiple-of-eight length invalidates that promise even when both bases are aligned and every accessed byte lies inside the copy intervals. This is an inferred source-IR defect found by reading the retained implementation, not a recorded guest corruption or verifier verdict.

## What happened

On 2026-09-18 [a59d3700](https://github.com/eunomia-bpf/ebpfos/commit/a59d3700ceb77c69820ba3451c7313d9babddf74) changed the generated memcpy/memmove word accesses from align 1 to align 8. Its [complete memory provider](https://github.com/eunomia-bpf/ebpfos/blob/a59d3700ceb77c69820ba3451c7313d9babddf74/tools/component-gen/target_component_providers.py) tests only the low bits of the two base pointers. Forward words start at offset zero and advance by eight. Backward words start at `length - 8` and decrement by eight; the provider neither checks length alignment nor peels the high byte tail before taking the word path.

Unexecuted illustration inferred from that source: let an adequately sized buffer have eight-aligned base B, source B, destination B+8 and length 9. The overlapping memmove selects the backward path; both base tests pass. Its first word loads at B+1 and stores at B+9 with align 8, although neither address is eight-aligned. Both words are within their respective nine-byte intervals. Bounds and correct copy direction therefore do not establish the access-alignment claim.

The commit reports llc-18/bpfel/v3 emission shrinking memcpy 90→57 and memmove 89→56 instructions, and the forward word body approximately 44→7. These are attributed emitted-code counts, not a throughput result. Its [whole retained host test](https://github.com/eunomia-bpf/ebpfos/blob/a59d3700ceb77c69820ba3451c7313d9babddf74/tests/target-source-closure/test_target_component_providers.py) runs LLVM module verification and backend compilation with `-bpf-stack-size=32768`; it neither executes these overlap/length cases nor submits them to the stock BPF verifier. LLVM structural verification cannot establish that a dynamic address satisfies its declared alignment.

On 2026-09-24 [fd1d9de9](https://github.com/eunomia-bpf/ebpfos/commit/fd1d9de91756214649f99b32ef93a95d11ad51c5) removed both copy word paths and the pointer-to-integer alignment tests, leaving directional byte loops. Its stated purpose was preserving BPF pointer provenance. The deletion also eliminates this false alignment promise; attributing that additional effect is an inference, not a claim that the author diagnosed it. The [later retirement](https://github.com/eunomia-bpf/ebpfos/commit/6c54c861) removed the old generator route. No new run or results directory was created for this lesson.

## Root cause

The implementation propagated alignment from the start of the copy to a backward cursor whose offset depends on the length. An offset preserves eight-byte alignment only when it is a multiple of eight. The source tests covered valid IR construction and emission, while the reported instruction improvement supplied no proof about that offset or source behavior.

## Options and trade-offs

Directional byte loops avoid this word-alignment promise and preserve overlap ordering, at the cost of more memory operations and potentially more verifier work. Neither their speed nor whole-program admission follows from this patch. Keeping the remaining old provider's unconditional volatility is a separate [memory-contract problem](copy-bounds-versus-memory-contract.md).

A compiler can use backward words when it proves alignment of each actual end address. With both bases eight-aligned, a length divisible by eight is sufficient for this particular path. Alternatively, peeling the high byte tail in reverse order can align the cursors before wide copying, with more control flow and obligations for overlap, volatility, fault effects and the final low tail. Declaring a weaker truthful alignment avoids the false IR promise but may make the backend expand a word into many instructions, as the historical counts show. These are available compiler choices, not measured repairs here.

Inventing align 8 to reduce instruction count changes the source contract. Today's automatic C++ lowering must carry facts proved from Linux source and address arithmetic; stock verification remains unchanged. The historical pointer-to-integer runtime guard also has its own pointer-provenance cost and supplies no object or lifetime authority. A source-faithful optimization fits current P2/P3/P4 only when its actual access and effect obligations hold; another ad hoc runtime admission check does not supply that proof.

## Decision and rule location

The historical word path was removed, so this specific implementation defect is closed by removal. General faithful copy lowering remains open under [design Compilation and P2/P3/P4](../../docs/design.md), including real extents, alignment, overlap, faults and ordering. [AGENTS.md Product architecture and Safety invariant](../../AGENTS.md) place product compilation in C++ and prohibit verifier weakening or bytecode repairs. The separate [backend alignment limit](bpf-memcpy-access-alignment.md) and [lost source alignment](source-load-width-and-alignment.md) lessons concern different failures; neither licenses stronger alignment than the actual address supports.

## Notice it early

For every declared alignment, derive the address as base plus the actual loop offset, in both directions. Include overlapping copies with aligned bases and lengths 8, 9, 15, 16 and 17, and compare complete source/destination bytes and guards when executing controls. Keep LLVM structural checks, emitted instructions, stock admission and source-equivalence observations separate. A successful forward case or an x86 machine's tolerance of misalignment does not prove a backward LLVM align-8 assertion.
