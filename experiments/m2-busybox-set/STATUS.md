# BusyBox kernel: whole-image measurement

**Current headline: WK individual admission pending; closure-complete pending.**
WK's compiler stage covers all 20,965 source functions; stock-load preparation
is ongoing. The full compilation/admission batch remains unfinished.
All-eBPF kernel boot/BusyBox remains untested.

| Metric | Current result | Denominator / evidence |
| --- | --- | --- |
| Source IR functions emitted | 13,623/20,965 (64.98%) | Complete compiler stage; 7,342 codegen failures |
| Auxiliary bodies emitted | 40/42 | Separate from the source denominator |
| Common core measured / emitted | 1,819 / 728 | Of 1,821 image functions; 1,091 compiler failures, two unmeasured |
| Stock-admitted | Pending WK full batch | [WK running baseline](../wk-whole-kernel/STATUS.md) |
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
source image. Twelve report controls pass, including WK's observed hidden-root
hazard: only named global-root verification counts as admission. Historical fixtures are excluded.
Keep dependency/link barriers separate
from actual stock-verifier rejections.

**Compiler-stage join:** `results/wk-20261007T223250Z/rows/*.json.gz` contains
one compiler outcome for each original source function. The snapshot separates
source and auxiliary compiler outcomes using saved names.
Admission and closure-complete are unknown until KVM loading
finishes. Raw: `results/m2-wk-compiler-join-20261007.tar.gz`.
The earlier failed runner diagnostic is retained in
`results/m2-wk-join-checks-20261007.tar.gz`.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 source/auxiliary verdict join; no compiler change | 0 | Twelve accounting controls and WK saved hidden-root verdicts; raw `results/m2-wk-root-join-20261007.tar.gz`; no execution claimed |
| WK compiler batch | Full-rerun admission delta pending | Stock-load preparation ongoing; no differential execution claimed |

## History and deferred work

Private-context results (101/21,462) and
[running/D_L](../../docs/history/m2-busybox-native-route-measurements.md) stay in
[history](../../docs/history/m2-closure-measurement-rounds.md).
[IDIOMS.md](IDIOMS.md) stays frozen.
[Switching](../../docs/idioms/component-switching.md) remains obligations only;
P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
