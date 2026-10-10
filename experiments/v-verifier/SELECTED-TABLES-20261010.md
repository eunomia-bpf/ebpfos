# Selected immutable tables

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Distribute a scalar read over both proved immutable table addresses, then select the scalar results | Focused `amd_pmu_event_map` independently admitted on canonical stock KVM; expected WK gain one; **full-run delta pending** | 4,096 separate native/eBPF KVM pairs, zero differences/six output words, 80 returns; two named globals safe; 397 processed instructions |

WK `001808`'s largest map-offset cluster has 110 functions. Its broader offset
class has 164 rows; screening selected-global bases finds one eligible read.
The other three have mutable or unknown alternatives and remain excluded.
The AMD function selects two complete ten-word constant arrays before indexing.
The pre-change pass folds neither. The new rule folds both complete addresses
using their actual extents and original modular offsets, without a clamp or
new pointer contract. The condition and its producing effects remain.

The same prepared Linux body and diagnostic entry produce baseline/final
objects of 20/48 slots. On canonical stock Linux `2d3e88d9f`, the baseline
rejects unbounded pointer arithmetic after 14 processed instructions; the
final named body independently passes after 206 and the complete load returns
zero. These entries are load-only and never executed. The same focused pair
also passes on image #108 (`48cdc9785170`). Verifier rules and limits are unchanged.

The generic C control configures the selected array through its own compiled
export and reads two inputs, retaining volatile configuration effects. Native
Linux boots separately on the canonical image; eBPF execution uses image
#108. LLVM is 18.1.3. New host checks compare 146 defined/wrapped addresses and
effects with native IR, test eight exclusions, and check repeat/native-target
preservation. Five existing table suites pass. An older expectation excluded
a differently sized array view despite the existing actual-allocation rule;
the pre-change compiler reproduces its failure. Corrected checks compare all
three actual cells and modular aliases, never an invalid fourth cell.

Raw: `results/v-selected-address-20261010/`, retained compressed as
[v-selected-address-20261010.tar.gz](../../results/v-selected-address-20261010.tar.gz).
[Key CSV](SELECTED-TABLES-20261010.csv) retains verdicts, host counts and the
failed expectation/prior-compiler control. Raw includes exact derived inputs,
objects, commands, compiler snapshots and guest logs. Canonical IR/BTF/images
were read in place. WK alone measures the full-image admission delta.
