# A late builtin introduced reads after the address ABI changed

LLVM can recognize an ordinary libc-named call during instruction selection,
even when its target has a real definition in the linked module. A memory ABI
rewrite must account for that later expansion.

## Evidence and cause

WK `wk-20261010T001808Z` rejected `regsafe`, `regs_exact` and
`acpi_pnp_match` at scalar-address reads. Fixed-size `bcmp`/`memcmp` calls
survived the compiler's read outlining because the fixed equality matcher
accepted declarations only. LLVM 18 subsequently expanded those ordinary
calls into direct byte loads from decoded scalar argument words. The new
loads had bypassed the source-read lowering.

The [regression report](../../experiments/v-verifier/REGRESSIONS-20261010.md)
and its CSV retain an isolated generic KVM baseline: 87 processed instructions,
`R6 invalid mem access 'scalar'`. Preserving the real compiled call and using
the corrected physical return metadata admits the final control in 516
processed instructions; separate native/eBPF KVM runs match on 4,096 inputs.
Two Linux global bodies regain named independent admission. The ACPI body's
later million-instruction rejection remains open. Raw:
`results/v-wk-regressions-20261010.tar.gz`.

## Repair and trade-off

`idioms/address_value_arguments.h` marks ordinary calls `nobuiltin` when
their enclosing body's incoming read-address interface changes. This keeps
the compiled callee and its source effects. Existing fixed equality lowering
in `idioms/fixed_memory_equality.h` also handles defined, enabled builtin
targets before the interface changes. Magnitude/ordering observations and
explicit builtin exclusions retain calls. This exposes ordinary reads for
the existing compiler analysis without adding memory authority.

Expanding equality can remove a costly callee loop, but increases caller
instructions. Retaining a call preserves its result contract but can expose
unresolved callee or loop failures. Both require actual stock checks;
neither justifies changing verifier limits.

A host diagnostic that retargeted already lowered BPF IR to x86 failed on
`llvm.bpf.passthrough` (`host/native-lowered-object.log` in the same archive).
It supplies no execution evidence. The differential oracle instead uses
the saved, unmodified C control bitcode on a separately booted Linux image.

The safety and execution rules remain in [AGENTS.md](../../AGENTS.md).
