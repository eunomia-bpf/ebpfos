# Original fixed-signature declarations for compiled component imports

Raw: `results/rt-source-interfaces-20261019-01/`;paired baseline
`results/rt-provider-wave-20261019-01/`,pushed5832e74c8. All73 names,10 configured
original C TUs,kernel bb9c7a44d,image72,compiler0d3c5f9ab/NULL64391e131,
checked compiled-import tool bbecc1b13,and the shared source→verify→named switch
pipeline remain fixed. Only the two source-declaration plugins are rebuilt.
The exact changes,build commands and original-source receipts are retained.

The real fifo_open/stream_open source comparison first differs in a flexible
array reachable through inode/file types:the reconstructed BTF view has count0,
while original C debug information has unspecified count-1. The compiler's
existing source declaration witness captured variadic imports only. It now
captures called,prototyped ordinary externs too,and consumes their actual C
types before optimization/native boundary adaptation. Builtins,unprototyped
functions,definitions and annotated declarations stay outside the mechanism;
function/parameter tags are not dropped. No unknown array bound is treated as
zero,no source-type comparison is relaxed,and no pointer/extent/native-call
permission is invented. The separate actual provider body remains mandatory.
The host diagnostic is retained under the baseline's source-interface-*-diagnostic
receipts;it is not execution or verification evidence.

Real frontend controls at-O0,-O2 and-Os preserve fixed/variadic source types,
assembler names and flexible arrays while refusing tagged witness inputs.
Their executable function bodies and emitted machine text remain identical to
ordinary compilation,and LLVM verification passes.
[Controls](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/controls.csv).

**The real fifo_open/stream_open import ABI refusal clears.** The existing
checked linker joins pipe_lock,pipe_unlock and stream_open bodies,including
its existing proof for an actually unused pointer argument. The complete
stock load now stops at missing __wake_up,whose requested source body itself
refuses its actual reference/argument contract. No native fallback is counted.
The incomplete round_pipe_size_ul source record still refuses. All13 previous
complete admissions retain: **45 compile,13 completely admit,8 prepare,6 link;
new own-entry names0,frozen union3552 unchanged.**
[All73 paired outcomes](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/comparison.csv),
[actual imports/refusals](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/provider-imports.csv),
[current refusal classes](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/refusal-classes.csv).
This generic compiler repair is shared by component source builds;there is no
per-function handling or second experiment runner,and no whole-image batch.

Separate native/compiled KVM guests run BusyBox FIFO traffic while all6 eligible
entries settle6→0→6→0. 30 byte checks pass,6 foreground windows
match native,and 275 native/2617 compiled background digest checks all pass.
The removable sample observes1908 compiled pipe_unlock calls;the other5 have
zero observed calls. Entry binding and observed execution remain separate.
Per-function equivalence and per-call median/tail remain unmeasured;there is
no new timing study. New-link throughput is0/hour across129.438s of the
source-through-runtime replay. No verifier semantics or budget changes.
[Readback](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/live/readback.csv),
[function observations](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/live/functions.csv),
[background checks](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/background.csv),
[guest-only revalidation rate](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/throughput.csv).

Complete pipe and allocation replacement and mutable/shared-state two-algorithm
PoC6 remain unaccepted. The original allocation23 remains a subset of305 roots.
The remaining native-boundary/allowed-call,indirect-target,pointer/ownership
and execution-context refusals are retained,not converted into successful
replacement claims. This step advances one measured interface failure and
adds0 headline names.

Disk:retire1335 files/185242097 bytes of pushed inactive build
products,including the baseline provider-wave products after5832e74c8 is
confirmed pushed. Keep both RT roots below3GiB,the current active build and
native image,and raw inputs/extracts used by the comparison.
[Build retirement](../../archive/experiments/rt-live/source-interfaces-20261019-01-data/build-retirement.csv).

After the [manifest/provider replay](manifest-providers-20261019-01-analysis.md)
is pushed,its predecessor build andconsumed raw pipeline/runtime products retire.
The original manifest,complete verdicts,source selection/provider requests and
summary remain active comparison inputs. Committed extracts retain this
historical run;its full raw-output extraction is no longer available. Actual
callback metadata diagnostic inputs are copied to the new run before retirement.
