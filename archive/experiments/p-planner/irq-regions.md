# Opcode-bound local IRQ regions (2026-10-06)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ x86 pass binds an entire local save/restore region through LLVM MC:
`PUSHF64 / POP64r`, `CLI`, and an IF-bit-guarded `STI`. Constraints bind the
flag output; decoded opcodes select the transition. Templates are not matched.
Stock `bpf_local_irq_save/restore` carry the verifier's stack flag token.
No kernel change, verifier change, new descriptor or per-template KOperation.

The saved flags may feed only an AND with 512 and its equality/inequality
branch. The restore must postdominate the disable, and its enable block must
contain only STI. Join PHIs must select the same value from both source edges.
Exported flags, unmatched exits, extra instructions, differing join values
and section directives remain unchanged. Resource tokens are not serialized
into continuation frames; the existing loop split rejects their live storage.

LLVM 18.1.3 / Linux 7.1.8, kernel `c850dcfc0`, frozen instrumented image:
`/workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/`.
Image SHA256: `45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.
The comparator applies only this IRQ patch to R's frozen `4b8b168e` C++
recipe. The earlier PAUSE/graph step is excluded from this causal comparison.

| 992-root cut | Compiled | Stock admitted / bound | Clean running | Calls | Fallbacks |
|---|---:|---:|---:|---:|---:|
| Completed matching control | 768 | 22 / 22 | 21 | 4,973 | 0 |
| IRQ-only patch | 778 | 22 / 22 | 21 | 5,054 | 0 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-next-20261006.tar.gz](../../results/p-next-20261006.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#irq-regions).
