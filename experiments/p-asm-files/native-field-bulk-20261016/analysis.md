| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Apply existing scalar-load ABI projection with `--all` | WK pending; 6 outside interfaces advance, 0 scheduler-root gains claimed | Existing ABI family: KVM userspace 16,384 complete return/store pairs, 0 differences |

One pass screens 158 mismatched interfaces: seven actual-body exports, 151 retained refusals. The scheduler cut excludes inside `sched_use_asym_prio`; six outside interfaces import. `sched_rt_handler` stays unchanged because the earlier fixed-callback rule already handles its call. No new admission or activation is claimed. [All interfaces](interfaces.csv), [projections](projections.csv), [scoped receipts](source.csv), [11 cases](controls.csv). Explicit-list and bulk results match by function, independently of enumeration order.

Final KVM registers 7,363 IDs, registration/replacement 0. All 7,356 prior prototype/contracts and 241 per-CPU symbols/159,040 bytes match. Seven original bodies retain identical LLVM IR; seven exports have no forwarding call or SIMD. [Graphs](prototypes.csv), [layout](percpu.csv), [instructions](instructions.csv), [identities](identities.csv), [counts](counts.csv).

The initial link reused an obsolete initcall counter: Linux and the userspace family ran, but native registration did not. Regenerating 281 selectors from the new archive restores the initializer. The first guest receives no registration credit. An old numeric unit ID also selected the wrong function; fresh name inventory supplies the correct input. [Diagnostics](diagnostics.csv), [selection](selection.csv). The earlier `pick_task_idle` typed-return regression remains unresolved.

WK/RT: [replay](replay.py) against current coherent native/source IR and complete catalogs, regenerate initcall selectors with `retained_order`, and relink current L1. P's retained boundary-validation image is `.build/p-native-binding-bulk-20261014/scalar-loads/image-corrected`; it is not RT's newer substrate. Raw `results/p-native-field-bulk-20261016/` contains compressed failures, corrected guest, scoped IR/instructions and receipts. No new timing study, whole-image verification batch or verifier change.

After publication,removed the cited raw run,finished own scratch,the failed image and redundant final unstripped ELF: 3159 paths/802029568 allocated regular-file bytes,0 active readers;the consumed native IR/image and both shared P build roots remain. [Retirement](retirement.csv).
