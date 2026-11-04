| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Complete source fragments for native scalar-record ABI; retain all checked providers | Advanced5, admitted2 (__update_reg32_bounds,zext_32_to_64), lost0; newly linked0 | 13 real native APIs;319,488 KVM record comparisons,0 differences;out-of-frame calls reject |
| Reuse landed declaration-liveness repair | Six additional WK regressions recover complete admission | Exact saved inputs;no new rule orlink credit |

Raw:`results/p-split-records-20261019/`. Shared source→verify→prepare→named-switch pipeline;the whole53-name refusal class plus9 controls compiles60/62 andloads24. All53 source identities match. [Outcomes](outcomes.csv),[counts](counts.csv),[bindings](bindings.csv),[family](family.csv),[regressions](regressions.csv),[host controls](host-controls.csv),[identities](identities.csv),[live readback](live/readback.csv).

The native exporter covers13/22 real tnum candidates (previously1),preserves all22 original bodies andall93 prior registrations,without adding a KOperation orweakening type,context,definedness orverifier checks. Ordinary adapters contain scalar instructions andtwo output stores;no call to an original-body wrapper. Forty-six compiler controls/24,576 host ABI pairs and21 runtime host tests pass. Per-call cost is unmeasured.

The first whole-class live transaction refuses an entry-byte mismatch andrestores both touched entries;it earns0 links. All9 prior controls subsequently switch/restore with six native-equal workload windows. [Actual failed bytes](failed-entry-bytes.csv),[refusals](entry-refusals.csv),[failed setup attempts](setup-failures.csv) retain the limitations. The ABI family comparison executes actual registered kfuncs against unchanged native arithmetic;it is not an individual original-root differential. PoCs2/4 remain unaccepted. Next: reconcile the actual native patch site with the ELF fentry/reservation descriptor.

After ad72901f97 analysis/CSV push, retired 19059 completed raw/build paths and 1088860160 allocated path bytes (not net freed); 216 retained payload hashes and the nine-link readback pass. Two P roots remain below3GB; canonical inputs untouched. [Retirement](retirement.csv),[retained readback](retained-readback.csv).
