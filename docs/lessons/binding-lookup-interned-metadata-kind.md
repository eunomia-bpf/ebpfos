# A metadata lookup changed read-only discovery output

`Function::getMetadata(StringRef)` interns a missing metadata-kind name in
LLVMContext. Calling it during source prototype lookup changed serialized
bitcode even though printed IR and source instructions were identical.

The static-call control first failed its byte-identical discovery assertion.
`llvm-bcanalyzer` shows a new `ebpfos.binding` kind (41), enlarging the metadata
kind block from 198 to 204 words. `llvm-dis --preserve-ll-uselistorder` shows
only the input filename difference. Enumerating existing kind names with
`getMDKindNames` before the numeric lookup preserves discovery bytes; the
existing static-call controls and a scoped canonical lookup pass.

Evidence: [analysis/CSV](../../experiments/sc-static-calls/BINDING-VALUES-20261010.md),
`results/sc-binding-values-20261010.tar.gz`: `static-tests-first.log`,
`static-controls/{before,after}-bcanalyzer.log`, `{before,after}-order.ll`,
`static-tests-final.log`, `reference-query-final.json`. Product rule:
[binding.h](../../tools/componentizer/static_calls/binding.h). This is a host
serialization fact, not a verifier or execution result.
