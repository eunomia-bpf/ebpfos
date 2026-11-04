# Remaining original native bindings

| Group | Size | Newly compiled | Newly admitted | Differential |
|---|---:|---:|---|---|
| Original functions missing from registration | 27 /44 affected roots | 0 (32→32) | WK pending | None: unchanged Linux originals |
| Broad source marking, withdrawn | 27 | 21 losses; all recovered | No claim | Scoped compiler check |

[Entries](native-binding-bulk-20261014-entries.csv),
[all167 first failures](native-binding-bulk-20261014-bindings.csv),
[44 caller comparisons](native-binding-bulk-20261014-callers.csv),
[counts/identities](native-binding-bulk-20261014-summary.csv).
Leading worklist dependency `do_no_restart_syscall` blocks370 overlapping paths.
KVM registers5,622 IDs (5,594+1+27, all return0); all5,622 old/new complete
BTF graphs match. No entry tests or native body, kernel/verifier/budget changes.
The21 attempted compilation losses expose native addresses in global
initializers. Withhold the new marking; the existing import definition restores
all44 verdicts. Retain ten already-admitted support failures as eBPF.

The167 split into60 already-registered bindings,44 roots addressed by the27
registrations,22 variadic adapters,13 extern-data VAR gaps,10 admitted-support
bindings,10 generated targets,4 prototype mismatches,2 missing FUNC prototypes
and2 linker extents. Registration does not establish their resolution.
P owns binding/ABI work; SC keeps indirect target sets and native code values.

WK image `.build/p-native-binding-bulk-20261014/image`,
SHA`3d0f16bc679a7ce29b19562d959989ff45d2de45d437d4ee0266747e3d82668b`;
use unchanged `native-record-abi-20261014.def`, not the withdrawn marking.
[Capture](native-binding-bulk-20261014-capture.def) includes all27 originals.
The later split-record rule gains two compilations, admission WK pending.
[WK5,526 result](../../archive/history/wk-runs/wk-busybox-open-scope-20261014T200028Z-result/analysis.md):
0 newly admitted of1,012;93 own/78 closures unchanged. The former167 become
88 unresolved,74 earlier native-address stops and5 verifier failures;63 ABI
stops remain. Registration has not cleared either class.
Compressed raw `results/p-native-binding-bulk-20261014/` retains registry KVM,
all prototype comparisons, census, compiler attempts and commands. Initial
wrong-module IDs are withdrawn; all final44 names/IDs come from the consumed
module's own inventory. Original machine objects stay linked in place;
canonical IR/BTF/images are borrowed. Raw remains.
