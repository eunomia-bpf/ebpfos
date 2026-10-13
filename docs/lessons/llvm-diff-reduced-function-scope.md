# Module comparison crashed while reduced function pairs matched

The [callback-import repair/CSV](../../experiments/sc-static-calls/NATIVE-INITIALIZER-REGRESSIONS-20261013.md)
records LLVM 18.1.3 `llvm-diff` exiting −11 on two selected-source modules.
Both modules verify. Extracting the three compared functions individually
with `llvm-extract` yields three successful comparisons without changing their
instructions. The crash's cause is unisolated; function equality does not
establish equality of the enclosing modules or a closed source dependency set.

Raw: `results/sc-native-initializer-regressions-20261013/`;
`module-diff-initial-attempt.json.gz`, `callback-body-diff.log.gz` and
`body-diff-commands.json.gz` retain the failure and bounded successful scope.
