# Preserve imported assembly declarations

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Assembly lifting preserves an already checked native declaration | 0 measured; WK pending | Six generic host cases; 18 batch tests; actual imported declaration byte-identical; no KVM execution |

WK `132940Z` and `134808Z` stopped before compilation at `native inventory still has a definition: nop_func`. On WK’s actual native-import output, selecting only this declaration and the five original ELF bytes reproduces inventory return 1 before and return 0 after. The unchanged reader emits one declaration-only native row, with no compiled body or admission credit. The source prototype, entry record and declaration remain identical. Unmarked, mismatched and defined controls retain their behavior; the new positive control fails before the repair.

Raw: `results/sc-native-assembly-order-20261013/`; [key CSV](native-assembly-order-20261013.csv). LLVM 18.1.3; original ELF SHA256 `6fd788c7198253fb35302a571326f4990274b97eafbde2c6642ad769b7c7a0c4`. Inputs are read in place or streamed; no canonical image, IR or BTF is copied. Compressed raw includes scoped IR, source/build snapshots, commands, logs and failed setup attempts. Existing initializer deferral and inventory refusal remain. SC’s three prior admission losses still require their unavailable bindings; this preparation repair supplies no recovery claim. WK alone measures the containing whole-image delta.
