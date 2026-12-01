# A late builtin introduced reads after the address ABI changed

LLVM can recognize an ordinary libc-named call during instruction selection,
even when its target has a real definition in the linked module. A memory ABI
rewrite must account for that later expansion.

## What happened

On 2026-10-10 [3c3b569c](https://github.com/eunomia-bpf/ebpfos/commit/3c3b569c) repaired regressions from WK `wk-20261010T001808Z`, which rejected `regsafe`, `regs_exact` and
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

## Root cause

The frontend call classification and LLVM's later builtin recognition disagreed. A real definition did not prevent selection from introducing new reads after the compiler had outlined the source reads and changed their argument representation. The isolated rejection and the corrective pass ordering support this cause; the verifier correctly refused the resulting scalar dereference.

## Options and trade-offs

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

Keeping every call avoids this expansion but retains callee verification cost. Early fixed equality expansion costs caller code and must preserve the actual observed result: equality use is different from magnitude or ordering. A broad late byte-load replacement would have to recover lost source effects and is additional compiler effort. The selected C++ repairs preserve actual reads and real callee semantics under unchanged stock checks, fitting [Design P2–P4/P9](../../docs/design.md); cycles and whole-image gain remain unmeasured. The separate [host retargeting failure](bpf-specific-ir-native-retarget.md) supplies no execution evidence.

## Decision and rule location

The [address argument pass](../../tools/componentizer/idioms/address_value_arguments.h) owns late-builtin exclusion after address rewriting; [fixed equality lowering](../../tools/componentizer/idioms/fixed_memory_equality.h) exposes enabled defined/declared targets beforehand. The safety and execution rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). No source effects or verifier limits were weakened.

## Notice it early

Include defined libc-named targets, declarations, disabled builtins and observed comparison magnitudes in the same compiler control. Inspect emitted reads after all backend selection, then check the named Linux bodies and their later callees separately. A host equality test alone cannot detect a scalar-pointer rejection introduced at code generation.

## Related lessons

On 2026-10-11 the same late-builtin boundary also lost a direct dependency.
WK `wk-20261011T175901Z` records only `strcat` for
`acpi_ut_get_expected_return_types`, but its saved BPF object has executable
direct-call relocations to both `strcat` and `strlen`. WK's completed ranking
attributes one unresolved compiled binding to `strlen`. The generic C++
`whole_kernel/compiled_calls.cpp` scanner now augments source edges with
actual emitted calls before linking/reporting, preserving the original graph,
open bindings and missing-target obligations. The selected graph changes
from two bodies to three with byte-identical object evidence; eight artifact
controls and 67 related WK host controls pass. No KVM execution or admission
gain is claimed: [analysis and CSV](../archive/experiments/sc-static-calls/COMPILED-CALL-EDGES-20261011.md),
raw `results/sc-compiled-call-edges-20261011.tar.gz`.
An initial LLVM 18 library-simplifier diagnostic also asserted when querying
`CallBase::hasFnAttr(Attribute::NoBuiltin)`; use `CallBase::isNoBuiltin()`.
The corrected diagnostic leaves this actual dynamic call unchanged, so early
simplifier invocation alone would not repair the dependency. Both logs are
retained in the same raw archive. Inspect emitted dependencies as well as
emitted reads; a source graph alone misses later ordinary calls.

[Physical void result](physical-void-result-btf.md), [native retargeting](bpf-specific-ir-native-retarget.md), [regressions before new rules](regressions-before-new-rules.md), [source read effects](nofault-reader-effect-order.md).

The [2026-10-17 actual-body import/CSVs](../experiments/p-asm-files/native-readonly-bodies-20261017/analysis.md) repeats the late-read boundary: `dattrs_equal`'s earlier address-word ABI cannot authorize the now-visible byte loads. Its native-prototype rejection moves to a scalar-memory rejection,with0 admissions. Restrict this new rule to the observed unsized `void *` interface;ordinary scalar-pointer imports stay unchanged,including a dedicated refusal control. Compiling an actual body preserves its operations but does not recover lost pointer capabilities.
