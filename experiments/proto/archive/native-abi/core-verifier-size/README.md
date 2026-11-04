# Large core functions and block boundaries

Question: what stops large core functions before stock admission, and how much
state would splitting at every basic-block boundary move?

Setup: ten named functions from the canonical Linux IR, the saved LLVM 18.1.3
compiler in `.build/wk-whole-kernel/20261010T001808Z`, and the canonical stock
`2d3e88d9f` image in real KVM. Existing passes and verifier limits are unchanged.
Four emitted objects were offered to libbpf; entries were never executed.
`boundaries.cpp` measures SSA liveness on the prepared source, including PHI
inputs on their predecessor edges. This is a static cost estimate, not a split
implementation or a performance measurement.

| Function | BPF instructions | First obstacle | Blocks / edges | Largest edge: values / pointers / packed bytes |
|---|---:|---|---:|---:|
| `schedule` | — | typed CPU storage binding | 8 / 11 | 1 / 1 / 8 |
| `__schedule` | — | unresolved indirect calls | 74 / 120 | 14 / 12 / 101 |
| `__alloc_frozen_pages_noprof` | — | typed CPU storage binding | 21 / 32 | 10 / 6 / 64 |
| `__alloc_pages_slowpath` | — | typed CPU storage binding | 101 / 180 | 39 / 16 / 217 |
| `__alloc_pages_noprof` | 6 | libbpf cannot resolve real callee | 3 / 3 | 1 / 1 / 8 |
| `kmem_cache_alloc_noprof` | — | LLVM unimplemented opcode 22 | 3 / 3 | 3 / 2 / 20 |
| `vsnprintf` | 556 | libbpf cannot resolve `pointer` | 88 / 138 | 18 / 11 / 130 |
| `format_decode` | — | aggregate return ABI | 33 / 52 | 7 / 3 / 42 |
| `number` | 246 | libbpf cannot resolve `put_dec` | 55 / 87 | 16 / 3 / 73 |
| `__bitmap_equal` control | 67 | load entry reaches 8,193 pending jumps | 8 / 12 | 5 / 2 / 36 |

Only the control load reaches the verifier: 172,077 processed instructions of a 1,000,000 budget, 1,705 states, maximum four states per instruction. Its entry reaches 8,193 pending jumps before the named root is independently checked. No large core body reaches a measured verifier limit here; no entries execute.

Open: CPU storage, call target/ABI and callee resolution. A block split would move up to 39 live values and 16 pointers; the static edge totals imply 9,534 value stores/loads for slow allocation and 3,670 for `vsnprintf`, not dynamic execution costs. No split is proposed as a verifier fix.

The later [call-chain stack control](../../../../../archive/experiments/proto/archive/performance/call-chain-stack/README.md) qualifies the historical estimate: stock private stacks can permit a chain above 512 total bytes; combined limits depend on entry type and tail-call presence.

Raw: [results/proto-core-verifier-size-20261010-matched/](../../../../../results/proto-core-verifier-size-20261010-matched.tar.gz) (rows, boundaries, compiler logs and KVM load evidence). The earlier [results/proto-core-verifier-size-20261010/](../../../../../results/proto-core-verifier-size-20261010.tar.gz) is an invalid selection attempt. Full cost qualifications and reproduction commands remain in history.

[Full technical record and rounds](../../../../../archive/history/2026-10-10-proto-core-verifier-size-rounds.md#readme).

[Evidence-link repair audit](../../../../../results/docs-cleanup-core-evidence-links-20261010.tar.gz).
