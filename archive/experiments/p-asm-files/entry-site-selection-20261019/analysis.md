| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Apply stock ftrace offset validity at native entries | Admitted 0; newly linked 2 (__update_reg32_bounds, zext_32_to_64); lost 0 | 13 native ABI APIs; 319,488 KVM record pairs, 0 differences; 11/11 links restore |

Raw: `results/p-entry-site-selection-20261019/` (successful replay: `after/`). The shared named pipeline re-loads the same 12 objects; 11 link together, preserving all 9 prior links and the existing pointer-load refusal. Stock x86 disables fentry beyond offset 4; the reservations moved it to 9. L1 and the host planner now select the existing checked reservation. Type, context, byte, observer and rollback checks remain. [Outcomes](outcomes.csv), [readback](live/readback.csv), [family](family.csv), [planner](planner.csv), [failed bytes](diagnostic-entry-bytes.csv), [trace availability](diagnostic-ftrace.csv), [setup refusal](setup-failures.csv), [registry](registry.csv), [source facts](source-facts.csv), [regression recheck](regressions.csv), [identities](identities.csv), [tested code](tested-code.csv).

RT/WK image: `.build/p-native-binding-bulk-20261014/entry-site-image-20261019/image/`; its sibling `scalar-imports/native-set.def` retains exactly 105 registrations. Rebuild entry metadata with the landed helper. Individual replacement-root hits and per-call cost are unmeasured; PoCs 2/4 remain unaccepted. Whole-image totals are not summed here.

After 71d2a07c4c analysis/CSV push, retired 13738 completed raw/build paths and 729473024 allocated path bytes (not net freed); 32 retained payload hashes and the 11-link readback pass. Two P build roots remain below 3 GB; canonical inputs are untouched. [Retirement](retirement.csv), [retained readback](retained-readback.csv).
