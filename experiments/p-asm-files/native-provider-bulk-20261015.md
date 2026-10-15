# Bulk native provider replay

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| One C++ batch for private C bodies; existing formatted exports regenerated | WK pending; **92/164 providers recovered**, 72 remain | Host: **41 complete LLVM/native-object pairs identical**, three wrong-unit refusals; changed record layout still refuses |

The 92 providers occupy 42 original owning units. Their BTF graphs match in the
existing image’s full type context; standalone partial BTF retains 38 FWD
differences. This is a host diagnostic, with no new KVM execution or timing.
Bitcode differs through context metadata-kind tables; actual hashes stay distinct.
**The combined 5,808-entry/checked-dispatch image remains incomplete.** The current
image stays unchanged; the remaining 72 include seven proved separately.

[Providers](native-provider-bulk-20261015-providers.csv), [units](native-provider-bulk-20261015-units.csv), [final owners](native-provider-bulk-20261015-owners.csv), [controls](native-provider-bulk-20261015-controls.csv), [all 164 providers](native-provider-bulk-20261015-remaining.csv), [counts](native-provider-bulk-20261015-counts.csv).
Raw: results/p-native-provider-bulk-20261015/; compressed actual units, generators,
drivers, native/BTF comparisons, initial failures and corrected controls.
