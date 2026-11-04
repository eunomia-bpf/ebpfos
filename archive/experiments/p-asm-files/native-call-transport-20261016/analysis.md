| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Carry checked native-call witnesses through compiler imports and image-ID remapping | 0 new; 18 bindings retained in the actual iterator body; WK admission pending. | 18 transport/import controls and 54 existing linker controls pass; three actual ELF comparisons are byte-identical. |

The generic mechanism applies to every compiler-created import and every image
relink. It restores valid witnesses against the old image, removes obsolete
strings, remaps the original checked records and stamps matching new records.
Ordinary calls stay open; a stale witness that happens to match future IDs
cannot become a native dependency. Four transport cases and two import cases
fail before the repair and pass afterward.

The actual `__pick_last_entity` input is WK's retained regression unit. All18
iterator calls move from the 7,218-ID image to the 7,321-ID image; both arms
retain18 checked calls after O2. This does not claim another recovery beyond
U's already published iterator repair. The same return/store instruction
family previously matched [200,000 KVM userspace pairs](../native-call-witness-20261016/analysis.md);
no new execution or timing study ran here. Complete ELF equality at binding,
remapping and O2 demonstrates zero added executable instructions.

[Controls](controls.csv), [binding IDs](bindings.csv), [function](functions.csv),
[ELF comparisons](instructions.csv), [identities](identities.csv).
Raw `results/p-native-call-transport-20261016/` retains compressed commands,
failed/corrected host builds, tests, units and objects. The first host build
omitted the linker's existing `-fexceptions` override; corrected builds pass.
Canonical IR/BTF/images remain borrowed. No separate module/whole-image batch,
new kfunc, verifier change or original-function execution is claimed.

After `406540abf` was pushed, retired this step's raw output, temporary compiler tree and scratch directory: 1364 files / 15753216 allocated bytes; zero active readers. [Removal record](retirement.csv).
