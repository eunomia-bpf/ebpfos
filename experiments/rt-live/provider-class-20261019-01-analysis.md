# Checked compiled providers in the shared source pipeline

The generic component linker clears both callers in the next native-permission
class. In the retained 17-root cut, complete admissions rise **6→8**, with no
losses; three entries now switch together and `disable_TSC` is newly linked.
The frozen checked union moves **3,551→3,552**. Its 16,672 observed calls are
new execution evidence, giving 261 witnessed names on the frozen baseline.
`cr4_update_irqsoff` is separately covered as a compiled provider inside that
caller; it has no patchable entry and is not added to the own-entry headline.
[Outcomes](../../archive/experiments/rt-live/provider-class-20261019-01-data/outcomes.csv),
[headline](../../archive/experiments/rt-live/provider-class-20261019-01-data/headline.csv),
[caller coverage](../../archive/experiments/rt-live/provider-class-20261019-01-data/covered-through-callers.csv).

Raw evidence: `results/rt-provider-class-20261019-01/`. This resumes verification
of the actual original-source products from the preceding
[registration replay](registration-class-20261019-01-analysis.md), rather than
claiming another source compilation. Those products came from 15 configured
unmodified C TUs, kernel bb9c7a44d, LLVM18.1.3, compiler0d3c5f9ab except NULL
checks64391e131, and the recorded Kbuild configuration. The new run uses the
same 72-declaration native image and frozen06c6bf49e runtime plus the landed
registration serializer and this provider orchestration. Foreign pending
image-builder, measurement and entry-service changes are not consumed. There
is no whole-image eBPF batch, new KOperation or verifier/budget change.

`tools/rt.py source --component-closure` is the public entry point. It first
checks the independently compiled roots on the actual image, preserving
`independent-verified.json.gz`. Imports into a completely admitted provider in
the same selected cut use the existing C++ `compiled-imports --replace-native
--link` tool, which checks logical source and physical register ABIs. The
shared load-driver helper rebuilds the complete graph and sends it through
ordinary stock verification before entry preparation. Actual source-derived
field rows retain their caller and provider owners, including during entry
relocation. No pointer bound, permission, ABI or native-forwarding body is
invented. A newly admitted provider can unblock the next round; failed
attempts retain their receipts and cannot displace an admitted caller.
Default source mode retains independent own-body measurement.
[Separate verdict scopes](../../archive/experiments/rt-live/provider-class-20261019-01-data/source-comparison.csv),
[load fields](../../archive/experiments/rt-live/provider-class-20261019-01-data/component-fields.csv),
[entry fields](../../archive/experiments/rt-live/provider-class-20261019-01-data/entry-fields.csv).

Both `disable_TSC` and `enable_lass` now pass complete-graph verification with
the real compiled `cr4_update_irqsoff` body. `enable_lass` still refuses its own
entry because it has no trace patch site. The common entry service settles
**3→0→3→0**, with 15 matching entry-byte checks, six decoded replacement
destinations, zero controller errors and six native-equal BusyBox windows.
The three entries are `disable_TSC`, `unwind_deferred_request` and
`perf_sample_event_took`; the last two have zero observed calls.
[Switch journal](../../archive/experiments/rt-live/provider-class-20261019-01-data/live/readback.csv),
[per-function observations](../../archive/experiments/rt-live/provider-class-20261019-01-data/live/functions.csv).
Fourteen own-entry refusals remain: nine unavailable checked native imports,
four patch sites, and one actual sleepable-program context. The provider is
included in those four own-entry refusals while its caller coverage is reported
separately. No refusal is waived.
[Refusal classes](../../archive/experiments/rt-live/provider-class-20261019-01-data/refusal-classes.csv).

Two ordinary processes share CPU1 while BusyBox and the switch service run.
One alternates PR_SET_TSC(SIGSEGV/ENABLE), verifies PR_GET_TSC, yields, and
checks the expected exact-PC RDTSC fault; the other stays enabled and checks
that its RDTSC does not fault. Timestamp values are discarded. The separate
native guest passes 8,307 controller and 8,305 reader checks. The compiled
guest passes 57,999 and 57,881 across all five switch phases: **132,492 checks,
zero failures**. This exercises real task flags and CPU scheduling state under
interleaving. It is global same-source replacement, not simultaneous
per-process selection of two algorithms. It is not acceptance of mutable
PoC6, the complete pipe path, or the complete allocation path.
[Process checks](../../archive/experiments/rt-live/provider-class-20261019-01-data/process-state-checks.csv).

Native `set_tsc_mode` calls the original `disable_TSC` entry. The actual patched
entry points directly at that function's loaded JIT export rather than its
synthetic load wrapper. Disassembly of the loaded bytes shows one direct call
from that export to the compiled `cr4_update_irqsoff` export; it does not call
the native provider. The existing native instruction boundaries remain checked.
Raw `disassembly/` records the native caller, both native bodies, the loaded
wrapper and both loaded bodies, split using their actual export offsets and
addresses. The wrapper is outside the patched call path.
[Resolved compiled edge](../../archive/experiments/rt-live/provider-class-20261019-01-data/compiled-edges.csv),
[static instruction counts](../../archive/experiments/rt-live/provider-class-20261019-01-data/code-shape.csv).

These dumps still show compiler/JIT overhead: 48 instructions in the compiled
root versus 26 native, and 31 in its provider versus 11 native. Native Linux
inlines the CR4 policy into `disable_TSC`; the compiled graph retains a direct
provider call and its register saves. Additional frame/landing instructions,
scratch-register initialization, bit-test result materialization, and per-CPU
base setup remain visible. This is a code-shape observation, not a complete
instruction attribution or a timing result. No timing study was added;
per-call median/tail and individual-function equivalence remain unmeasured.
The process-state checks and aggregate native differential have their stated
scopes and are not a proof for every input or interleaving.

Twenty-six host orchestration controls pass, including refusal of providers
whose root admits but complete load fails, mandatory verification of joined
graphs, and preservation of an admitted caller after a failed join. Actual
admission and switching claims above come from KVM, not those fixtures.
The complete scoped replay takes70.551 seconds, or51.0 new entry links/hour
for this one run; it is neither sustained throughput nor per-call cost.
[Controls](../../archive/experiments/rt-live/provider-class-20261019-01-data/controls.csv),
[interval](../../archive/experiments/rt-live/provider-class-20261019-01-data/intervals.csv).

Disk: after38785dce2 was confirmed pushed, retire57 completed image/link files
and pushed raw archives, **362,585,942 bytes**. Keep the actual images, SDK,
compiler tools and selected source products needed by the active run. There
remain two RT build roots, each below3GiB.
[Removed paths](../../archive/experiments/rt-live/provider-class-20261019-01-data/retirement.csv).
