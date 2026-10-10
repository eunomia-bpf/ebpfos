# Replacing a function body removed its binding contract

LLVM 18's `Function::deleteBody()` clears function metadata as well as
instructions. A generated entry's second target selection therefore lost
`ebpfos.binding`; another selection would skip that entry and source prototype
lookup would lose its contract.

The retained intermediate `rebound-missing-metadata.ll` has the selected entry
body and attributes but lacks its binding metadata. Saving and restoring all
function metadata around body deletion fixes the loss. The existing static
control now selects xor, add, then xor again, checking direct callers, the
address-bearing body and retained metadata after replacement. Two bindings
selecting the same target retain separate entries. Final LLVM verification
and BPF code generation pass; no runtime switch or KVM execution is claimed.

Evidence: [analysis/CSV](../../experiments/sc-static-calls/BINDING-VALUES-20261010.md),
`results/sc-binding-values-20261010.tar.gz`: `rebound-missing-metadata.ll`,
`static-controls-final/{bound,rebound,republished}.ll`, `static-tests-final.log`,
`codegen-counts.json`. Product rule:
[binding.h](../../tools/componentizer/static_calls/binding.h).
