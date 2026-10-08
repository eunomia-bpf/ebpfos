# BusyBox kernel: whole-image measurement

**Current headline: WK individual admission pending; closure-complete pending.**
WK's compiler stage covers all 20,965 source functions. Saved KVM output yields
4,096/13,627 prepared outcomes; 9,531 remain pending. Collection stopped on
`KeyError: '4672.libbpf'`; the full batch remains unfinished.
All-eBPF kernel boot/BusyBox remains untested.
Baseline limitation: isolated mutable globals could be folded during O2.
Source-equivalent admission is not established for this compiler output.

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
The image denominator is 21,462 ELF functions, including 497 without
original IR bodies. Separate this from the IR share; use saved
membership rather than recounting the changed persistent ELF.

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
image. Twenty report controls pass; named global-root verification
is required. Historical fixtures are excluded.
Keep dependency/link barriers separate
from actual stock-verifier rejections.

**Compiler-stage join:** `results/wk-20261007T223250Z/rows/*.json.gz` contains
one compiler outcome per original source function. Source/auxiliary outcomes
stay separate. Raw: `results/m2-wk-compiler-join-20261007.tar.gz`.
`--recover-saved` reads current and interrupted guest frames, validates whole
gzip checksums and requires duplicate outcomes to agree. Pending candidates
prevent publication. Raw recovery/readback:
`results/m2-wk-collection-checks-20261008.tar.gz`; current joined snapshot:
`results/m2-wk-join-20261008.tar.gz`.
Shared-state reporting check: `results/m2-wk-state-join-20261008.tar.gz`.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| M2 source/auxiliary/serial/state reporting; no compiler change | 0 | Twenty report controls and saved KVM readback; no new execution claimed |
| WK compiler batch | Full-rerun admission delta pending | Collection interrupted; no differential execution claimed |

## History and deferred work

Private-context results (101/21,462) and
[running/D_L](../../docs/history/m2-busybox-native-route-measurements.md) stay in
[history](../../docs/history/m2-closure-measurement-rounds.md).
[IDIOMS.md](IDIOMS.md) stays frozen.
[Switching](../../docs/idioms/component-switching.md) remains obligations only;
P10/VIEWS/model extensions are deferred under the
[current phase](../../docs/implementation.md#current-phase-whole-image-batch-failures-fixed-by-cluster).
