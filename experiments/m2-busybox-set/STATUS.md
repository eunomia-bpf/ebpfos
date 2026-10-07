# BusyBox kernel: whole-image measurement

**Current headline: WK individual admission pending; closure-complete pending.**
WK has completed a256-function diagnostic prefix, not a whole-image batch.
All-eBPF kernel boot/BusyBox remains untested.

| Metric | Current result | Denominator / evidence |
| --- | --- | --- |
| Source IR functions compiled / stock-admitted | Pending WK full batch | 20,965 original canonical IR definitions; [WK running baseline](../wk-whole-kernel/STATUS.md) |
| Closure-complete | Pending join of that batch | Every reachable body admitted; no external native implementation or open target set |
| All-eBPF boot and BusyBox | Untested | Requires the whole kernel and compiled runtime |

Canonical: Linux`2d3e88d9f`, LLVM18.1.3,
`/workspaces/canonical/20261006-2d3e88d9f/` ([inputs](canonical.json)).
The recorded image has21,462 ELF function names, including497 without original
IR bodies. Report the WK IR share and configured-image share separately;
missing assembly bodies are not completed work. Persistent`vmlinux` differs
from its published hash; retain the recorded denominator and matching saved
IR/BTF/image/config rather than silently recensus that changed ELF.

## Core first

[CORE.md](CORE.md): the known common dependency closure contains1,821 image
functions plus104 binding/helper nodes, reached by13,672/21,462 roots (63.70%).
Locking/scheduling/printk/allocation share a1,275-node cycle. Raw ranked lists:
`results/m2-core-20261007.tar.gz`. These are dependency priorities, not measured
rejections or predicted admission gains.

## WK results join

`python3 experiments/m2-busybox-set/join_wk.py --run results/wk-<UTC> --out results/m2-wk-join-20261007 --publish`
recomputes closure conjunction from source and auxiliary verdicts; only source
bodies enter the IR denominator. Missing/unadmitted helpers and open edges
block callers. It refuses diagnostic/incomplete headlines and a different
source image. Ten report controls pass. Historical fixtures are excluded.
Keep dependency/link barriers separate
from actual stock-verifier rejections.

**Diagnostic only:**`results/wk-20261007T221831Z`:256 attempts,0 emitted,
0 admitted,0 stock loads; all stop at`LLVM ERROR: P_X86_TABLE is required`.
Seventeen core members were attempted; none compiled. M2's independent join
agrees with WK (0 closure-complete in the prefix). This is runner configuration,
not256 idiom failures. WK has since wired the table and started its full watch
run; its results are pending. Raw join/checks:
`results/m2-wk-join-checks-20261007.tar.gz`.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 source/auxiliary verdict join; no compiler change | 0 | Ten accounting controls; raw `results/m2-wk-auxiliary-join-20261007.tar.gz`; no execution claimed |
| WK runner table configuration corrected | Full-rerun delta pending | No stock load in the failed prefix |

## History and deferred work

Pre-phase review finished at101/21,462 roots in checked private caller contexts:
54 selections/84,032 paired cases/zero differences. This is **not** the new
whole-image headline. [Review](LINEAR-SHA-REVIEW.md),
[history](../../docs/history/m2-closure-measurement-rounds.md),
raw`results/m2-linear-sha-round-20261007.tar.gz`.
[Prior running/D_L results](../../docs/history/m2-busybox-native-route-measurements.md)
remain historical. [IDIOMS.md](IDIOMS.md) is the frozen pre-batch census.
[Switching](../../docs/idioms/component-switching.md) is a two-page obligation
list; P10/VIEWS and model extensions are deferred per the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
