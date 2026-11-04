# Reuse scalar-input normalization at ordinary C imports

**Scheduler linked count stays237/827:** core91/331, fair27/87, rt5/42,
deadline17/76. [All23 files](files.csv). No file is complete.
The seven remaining register-ABI import failures from the preceding31-caller
check now all emit entry objects, **0→7**. Both real KVM arms refuse all seven;
there are zero new verified or linked functions. [Counts](counts.csv),
[all seven before/after callers](arrivals.csv).

The generic C++ defect is a missed use of the existing scalar-input rule.
Independent BPF-global definitions remove narrow native input-extension
preconditions so LLVM emits the required width normalization. Their retained
callers can still promise `i1 zeroext`. Ordinary Fast-to-C imports required
identical extension attributes, rejecting a stronger caller promise that the
real compiled provider does not need. The packet import path already handles
this case. Reintroducing the precondition at the definition would suppress
its required normalization.

`compiled-imports` now reuses that same one-way proof for ordinary C imports.
Only unnecessary `signext`/`zeroext` input promises on integers narrower than64
bits may differ, and only for an actual compiled BPF-global provider. The
complete source graph, physical signature, target, original/source convention,
all direct callsites and every other register attribute must still match.
After those proofs, the existing normalizer removes the declaration promise;
the actual calls retain their stronger attributes and all argument values.
Provider bodies and input normalization stay unchanged. Return promises,
new/opposite input promises, full-width words, native interfaces, escaped code
addresses and incompatible callsites keep their checks. No adapter, bound,
trust annotation, memory permission or verifier change is introduced.
[API description](../../../../tools/componentizer/component_link/README.md),
[existing scalar-input rule](../../../docs/idioms/scalar-entry-extension.md).

The class is `sched_set_stop_task` in core.c, followed by six syscalls.c
callers, all using `_sched_setscheduler`. Each actual pair loses exactly one
obsolete declaration promise. A C++ LLVM reader checks all seven imports:
all actual operands, including priorities99/1/50/49 and the Boolean source
values, remain equal; actual call extension attributes remain equal.
[Real call inspection](callers.csv). The retained source units and50 compiled-only
providers are identical between the two preparation arms. Only this C++ import
change differs; no refreshed image or live concurrent plugin enters the pair.

All **89 final host controls** pass, with19,729 bounded host return-and-memory
comparisons. The new36-control suite includes ten previous failures, ten new
positive imports over signed/unsigned1/8/16/32/63-bit inputs, and16 negative
cases. A local-only definition remains unbound; the other unsafe cases refuse.
`llvm-diff` confirms each positive provider body is unchanged; all actual call
attributes/operands and two-function shape remain intact, and ordinary BPF
code generation succeeds. Existing12 C-import,17 constant-projection and24
packet controls pass. These host pairs are diagnostics, not a Linux scheduler
equivalence proof or original-function execution claim.
[Controls](controls.csv), [suite counts](control-counts.csv).

Two real4-vCPU/2GiB KVM arms offer all seven newly emitted entries plus the
existing279. Both preserve and restore exactly279, including237 scheduler
functions, with zero cold-link/controller errors and duplicate observations.
All4194 entry-byte observations match. The normal workload succeeds; the
injected-failure workload fails as requested and restoration completes.
Each arrival refuses both loaded copies in both arms:28 refused loads.
[Arms](arms.csv), [entry observations](entry-bytes.csv).

The new failures are real, later obligations: five callers reach
`check_same_owner` and **fixed memory cannot erase typed write authority**
(U/V); `sched_set_stop_task` reaches an incompatible scheduler-class pointer
store (U/P); `do_sched_setscheduler` reaches a sleepable global in a
non-sleepable program (RT/P), with an additional diagnostic entry lacking its
user-address argument. Keep both messages and their scope. No refusal is
waived, and an emission is not promoted to admission.
[Every raw failure and owner](runtime-stops.csv), [cause-first classes](runtime-classes.csv).
The separate26 checked-dispatch obligations remain unchanged. Individual hits,
Linux return/state equivalence and per-call costs remain unmeasured;
there are zero new timing samples. WK's separate809 compiler count is not rerun
or recomputed here; no whole-image batch runs.

Raw: `results/sch-register-abi-20261016-07/`, including complete preparation,
controls, actual LLVM inspections, frozen inputs and both guest outputs.
The unchanged execution image is
`results/sch-native-link-20261016-01/execution-image/`: Linux7.1.8 build6,
LLVM18.1.3/BPFv4,7369 registered original IDs, vmlinux SHA256
`20746965c34b94bdb942648ed127f23402a1fdb207b14ba43b256196015b48ae`.
Its historical2048-subprogram cap is not pristine upstream256. No kernel,
registration, KOperation, write/lifetime contract or budget changes are made.
The compiler/header baseline comes from the previous pushed callback archive;
its before source/tool and the candidate source/tool are retained. The frozen
controller/manager/workload come from the existing SCH runtime archive; the
committed owned guest transport is pinned in `guest-transport.json.gz` so a
halted guest can be reclaimed after complete output. This changes transport,
not verifier input or kernel execution. The separate RT281 image and newly
published SC/P images are not adopted or summed here.

[Archive readback](archives.csv) retains the complete compiler, preparation and
runtime/recipes. Stable279 verified-entry triples and the separate50 unverified
provider triples remain unchanged. After `042d04310` was pushed, all three archives passed a second full readback
and the owned build was removed. All987 stable artifact paths remain
(837 for279 verified entries;150 for50 unverified providers). Zero SCH build
trees remain. [Retirement](retirement.csv).
Raw and borrowed evidence remain. [Initial diagnostic attempts](diagnostics.csv).
