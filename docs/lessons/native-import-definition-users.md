# Importing native bodies must preserve LLVM definition users

The [October16 scheduler preparation failure and CSV](../history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/preparation-failure.md)
stops before any of827 selected-root compilations. Expanding the compatible
native catalog leaves28 invalid internal declarations after replacing their
source spellings, and `sched_clock_noinstr` still aliases a now-declared
`native_sched_clock`. LLVM rejects both: declarations need external/weak
linkage, and an alias needs a definition. Successful per-unit replays did not
exercise these whole-source users.

The [repair and controls](../history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/native-call-sites.md)
erase an obsolete source spelling after replacing all uses with its checked
native symbol. Global preparation conservatively retains both alias targets'
original definitions; strict later unit imports keep their original ABI and
argument-contract checks. No synthetic wrapper or placeholder body stands in
for an alias. Unchanged LLVM verification passes, and the inventory retains
all827 scheduler bodies with zero native-body substitutions.

The same actual full-source run exposes two repeated image scans: validation
and native-call marking each visit every instruction for every native symbol.
Follow actual uses with the identical called-operand `stripPointerCasts`
predicate. A one-pass reference census agrees on787,923 direct calls across
21,482 functions and1,661,894 instructions; controls include casts, zero GEPs,
a mismatched call signature, aliases, indirect values and invoke. Each
existing ABI predicate remains in place. The validation-only candidate takes
409.762s and still fails; repairing both scans and definition handling passes
the same preparation in38.435s. These host times establish no admission,
source execution, per-call cost or complete-cycle timing gain.

Raw candidate scripts, exact inputs, diagnostics and controls are compressed
under `results/wk-sched-compiler-refresh-20261016T051102Z/native-call-sites-readback/`.
The canonical IR/BTF/images are borrowed. Check global users and verify the
complete prepared module before treating focused source success as a usable
whole-image preparation.

The [next actual cut and complete binding replay](../history/wk-runs/wk-sched-compiler-refresh-20261016T055459Z/catalog-preparation.md)
passes that initial repair, then exposes a second global-stage assumption:
binding reconstruction feeds the complete compatible catalog into strict
imports and stops on `SEQ_printf` before any selected unit exists. Carry
compatible-catalog mode through both global reconciliation points, without
reconstructing source frames after assembly. The real global binding and
ordinary unit preparation succeed; all827 bodies remain. An invocation of
the unchanged strict importer still refuses the same `SEQ_printf` prototype.
Global catalog preparation and final per-unit import checks are different
stages; passing the former establishes no root compilation or admission.

The [first complete827-root compiler checkpoint after these repairs](../history/wk-runs/wk-sched-compiler-refresh-20261016T062409Z/sched-compile/analysis.md)
records778 compiled versus562 in032528Z:216 gains/0 losses, with195 logic,
20 instrumentation and1 trace-forwarder compilation gains. These are not
own-body or real-entry admissions. Of234 earlier missing-frame-input stops,
213 now compile;20 reach an outside-binding refusal and1 reaches the unchanged
BPF stack limit. The49 current compiler stops are23 storage,22 outside
bindings,2 typed/aligned pointer exchanges,1 stack limit and1 native ABI.
The compiler cohort includes P's per-unit frame repair and the global
preparation fixes; this paired count does not isolate one patch's effect.
