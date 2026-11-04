# Inlined tree roots: admission and accounting, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Headline unchanged: 59/21,462 (0.2749%).** The following two executed
algorithms remain diagnostics, outside the confirmed function set. Ordinary
component-local inlining is allowed by the design. The current evidence join
requires a measured root to survive as a named body in the verified program;
surviving inline debug scopes alone cannot satisfy that condition. This is an
accounting limitation, not a stock-verifier rejection.

| Original root | Recorded separate native/BPF pairs | State words per pair | Fresh stock instructions / limit | Max / total / peak states | Verified source owner |
| --- | ---: | ---: | --- | --- | --- |
| `rb_first_postorder` | 256 / 0 differences | 40 | 4,240 / 1,000,000 | 25 / 352 / 143 | `tree_fixture` |
| `rb_next_postorder` | 256 / 0 differences | 40 | 2,935 / 1,000,000 | 9 / 226 / 125 | `tree_fixture` |

M2 copied each exact archived object before loading it in the pinned
four-vCPU canonical KVM image. Both load successfully, with the same verified
body membership and statistics as V's recorded admissions. The first program
contains `tree_closure_driver` and `tree_fixture`; the successor also contains
the compiled `__ebpfos_pointer_offset_index`. There is no external native
source implementation. Original source bodies are inlined into the owner:
first-node root 10 instructions, successor 21, and traversal helper 9 each.
These instruction counts are debug-scope observations, not source equivalence
certificates or independent public export proofs.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-inline-owners-20261007.tar.gz (record)](../../archive/history/data/m2-inline-owners-20261007.tar.gz.md), [results/v-tree-first-expanded-words-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-tree-first-expanded-words-2d3e88d-20261007.tar.gz.md), [results/v-tree-next-expanded-words-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-tree-next-expanded-words-2d3e88d-20261007.tar.gz.md), [results/u-queue-init-closures-20261007.tar.gz (record)](../../archive/history/data/u-queue-init-closures-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#inline-roots).
