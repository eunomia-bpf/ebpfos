# LLVM’s stack diagnostic included the valid 512-byte boundary

A generic backend stack-limit diagnostic is not an exact count of frames larger than the stock verifier’s limit. A boundary discrepancy can coexist with real oversized frames and must not prompt unneeded data relocation or a verifier budget change.

## What happened

On 2026-10-10 [6a74792f](https://github.com/eunomia-bpf/ebpfos/commit/6a74792f) measured seventeen stack-diagnostic candidates from WK `212020`: fourteen exceeded 512 bytes and three equalled 512. LLVM 18.1.3’s emission-only `-bpf-stack-size=65536` exposed stack-size metadata without changing source accesses or verifier limits. Ordinary LLVM rejected a tiny 512-byte fixture; unchanged stock `2d3e88d9f` in KVM admitted its visible -512 access and rejected -520/-1,024. These fixtures were load-only. [The report](../../experiments/proto/archive/performance/stack-frames/README.md) and `results/proto-stack-frames-20261010/` retain sizes and logs.

The seventeen candidates are no full-image count: failures before stack layout can hide other frames, and the measurements exclude accumulated call-chain stack. This lane reran none.

## Root cause

The backend diagnostic’s boundary behavior differed from the unchanged kernel’s accepted stack boundary. Larger real frames were a separate source/register-allocation problem.

## Options and trade-offs

Treating every diagnostic as oversize is simple but overcounts and can induce semantic changes. Reading actual emitted metadata with an explicitly diagnostic compiler setting takes small investigation effort while leaving stock admission decisive. A real generic stack lowering must preserve object lifetime, recursion, concurrency and effects; moving storage into shared globals is not automatically equivalent. P3/P4/P9 keep verifier limits unchanged and require actual frame/closure counts; this study measures no product performance gain.

## Decision and rule location

[Design Compilation and P3/P4](../design.md) own faithful lowering and stock verification; [AGENTS.md](../../AGENTS.md) owns real identities and prohibits budget raises. The emission setting remains a host diagnostic only.

## Notice it early

Separate exact-boundary and above-boundary fixtures, decode allocated frame sizes, and report earlier compilation failures as unknown rather than zero stack usage.

## Related lessons

[assembly stack and vectors](assembly-stack-and-vectors.md), [bpf call abi](bpf-call-abi.md), [shared state extraction](shared-state-extraction.md).
