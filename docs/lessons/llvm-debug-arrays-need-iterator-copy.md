# LLVM debug arrays need an iterator copy into SmallVector

The first October 10 integer-result pass build failed before execution:
LLVM 18.1.3 has no `SmallVector<Metadata *, 8>(DINodeArray)` constructor.
`DISubprogram::getRetainedNodes()` returns a typed tuple wrapper, not an
ArrayRef accepted by that constructor. Copying `nodes.begin(), nodes.end()`
preserves the existing parameter metadata while appending the generated
result parameter. Removing retained nodes would discard real argument facts.

The [integer-result report and CSV](../../experiments/v-verifier/INTEGER-RESULT-ABI-20261010.md)
retain the failed `build-abi.log` and successful final build under
`results/v-integer-results-20261010.tar.gz`. The corrected pass's host and KVM
checks are separate evidence; a successful constructor repair alone supplies
no admission or execution claim. The implementation is
`tools/componentizer/idioms/integer_result_abi.h`.
