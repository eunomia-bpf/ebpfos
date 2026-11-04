# Allocated flexible-array effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Carry acyclic PHI path facts through checked allocation arithmetic; use `allocsize` and every native BTF view to scope flexible-tail writes | Pending WK; two core registration writes scoped, no admission claimed | Not run; host source/dispatch controls pass |

In the canonical IR, the initial probe-array path requests 64 bytes. Its
24-byte probe copy and eight-byte NULL terminator now resolve to
`struct tracepoint_func.func`, including its erased code-storage mark. Both
remain callback writes. Of 30 stores/memory intrinsics in four selected
functions, 28 summaries are unchanged; their printed IR is identical.
The two other unresolved sentinel spans remain open. [CSV](allocated-tails-20261010.csv).

This addresses registration effects shared by the leading APIC/clock bindings
([ranking](PRIORITY.md): 8,922/8,917 compiled closures blocked). Other unknown
writers and update inputs keep those bindings open. Last completed WK headline
remains **2,856 own-body admitted / 2,650 closure-complete**; next containing
WK run and KVM differential are pending. No image round or new closure fixture.

Raw: `results/sc-allocated-tails-20261010/`, compressed as
`results/sc-allocated-tails-20261010.tar.gz` (`probe.cpp`, `source-before.csv`,
`source-after.csv`, source logs, `delta.json`, `checks.json`, build/control logs,
`command.json`, `compiler.txt`). Canonical IR/BTF are referenced in place.
LLVM 18 source-type controls and the existing dispatch control pass;
discovery preserves the control's bitcode byte for byte. Initial control
failures and minimal API reproductions are retained with the
[dead-arm](../../archive/lessons/negative-control-used-a-proven-dead-arm.md),
[LLVM enum](../../archive/lessons/llvm-overflow-result-is-a-scoped-enum.md) and
[BTF union](../../archive/lessons/btf-union-members-start-at-zero.md) lessons.
Publication also retains the recovered [shared-index collision](../../docs/lessons/shared-checkout-commits.md) in `staging-collision.json`.
