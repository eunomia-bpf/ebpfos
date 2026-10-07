# BusyBox kernel: whole-image measurement

**Current headline: WK individual admission pending; closure-complete pending.**
No completed whole-image per-function table has been published as of this
2026-10-07 update. All-eBPF kernel boot/BusyBox remains untested.

| Metric | Current result | Denominator / evidence |
| --- | --- | --- |
| Source IR functions compiled / stock-admitted | Pending WK full batch | 20,965 original canonical IR definitions; [WK](../wk-whole-kernel/STATUS.md) |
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

## WK join

Use one completed full batch's compressed per-function table and its own
prepared graph. Closure coverage is the conjunction of its verdicts over every
reachable member, including generated bindings/helpers; propagate missing,
unadmitted and unresolved-target dependencies back to callers, including cycles.
Never merge old private fixtures or a diagnostic prefix into a full-batch count.
Keep compiler failures, dependency/link barriers and actual stock-verifier
rejections separate. WK currently links actual callee bodies before loading;
its dependency-barrier rows are not independently measured verifier failures.
Publish each generic rule as: rule, newly admitted functions in the next full
batch, representative separate-native/BPF KVM differential test.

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
No new census, compiler rule, fixture or switching execution in this step.
