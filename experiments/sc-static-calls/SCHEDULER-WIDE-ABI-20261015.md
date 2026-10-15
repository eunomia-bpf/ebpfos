# Wide scheduler checked calls — 2026-10-15

| Rule / complete group | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Typed pointer registers + initialized scalar buffer | 2 five-argument scheduler callbacks | **2 functions advance**, admitted unmeasured, LLVM-validity losses **0** | 10 class signatures × 64 separate native/checked host inputs agree, including unaligned buffers |
| Buffer/ABI contracts | 117 compiler controls + 2 unknown wide shapes | Unsupported contracts/shapes stay refused | 7 invalid-target and 4 invalid-length traps; missing-size/ignored-buffer BTF refuse; ordinary renaming accepts |

Both source functions pass native BTF emission and the production importer.
Pointer parameters retain their source types/names; integer bits and the target
address occupy 24/32-byte buffers. The ordinary `__sz` contract checks the buffer;
the native entry checks exact length before reading it. No allocator, frame
acquire/release calls, pointer-to-scalar packing or new runtime mechanism.
Ten rewritten caller shapes generate BPF: **10 direct calls, zero callx**;
deepest observed direct R10 offset 32 bytes. This is code generation, not admission.
More than three pointer arguments, or scalar contracts needing their original
register, remain unsupported by this buffer format.

Together with the preceding disjoint checks, **152/152 scheduler indirect calls
and 66/66 direct address uses lower across 159 source functions**. This is a
derived source union, not another module/full-image run. P registration,
published eBPF ABI lifetimes, safe configured-image abort behavior, WK admission,
in-place execution and cost remain pending. Host SIGILL controls are not KVM
component-abort evidence. Global-initializer references remain outside this count.

P: [61 dispatch + 32 reference requests](scheduler-wide-20261015.requests.json),
[declarations](scheduler-wide-20261015.def), still **unregistered**. The original
logical prototypes remain the type witnesses; requests retain the original
physical arguments so the provider reconstructs the new native layout.
[Counts](SCHEDULER-WIDE-ABI-20261015-counts.csv),
[all group sites](SCHEDULER-WIDE-ABI-20261015-sites.csv),
[each new entry/stock-interface choice](SCHEDULER-WIDE-ABI-20261015-entries.csv).
Raw: `results/sc-scheduler-wide-dispatch-20261015/evidence.tar.gz` (frozen C++,
failed build, commands, host comparisons/traps, BPF object and contract mutations).
Canonical IR/BTF borrowed unchanged (`d391012a6ba4` / `2148e80a7b61`), LLVM 18.1.3,
pahole 1.25. No verifier, budget or KOperation change.
