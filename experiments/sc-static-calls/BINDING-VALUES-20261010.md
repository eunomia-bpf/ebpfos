# Static-call function values

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Translate trampoline function values to the typed binding entry; preserve entry identity and contracts across compiler target selections | Pending WK; no closed target set claimed | Existing static/indirect compiler controls pass; two BPF entries each emit one direct call and no CALLX. KVM differential pending |

Scoped canonical check materializes eight source bodies and rewrites three
bindings: APIC read, scheduler switch and page allocation. Nine direct uses,
one updater operand and two initializer references translate; four selected
source dependency graphs exchange trampoline names for binding entries.
`ktime_get_with_offset` stays unchanged. Entries remain incomplete declarations;
this reference check performs no target discovery or whole-image compilation.

The existing compiler control covers returned/stored binding values, compatible
BTF prototypes, two distinct bindings selecting one target, and three successive
selections. Direct callers and entry bodies follow each selection; addresses,
candidate dependencies and function metadata survive. Incomplete and unpermitted
selections still reject. The runtime publication/grace-period protocol remains
unimplemented. No native trampoline instructions are compiled.

[Key CSV](binding-values-20261010.csv). Raw:
`results/sc-binding-values-20261010.tar.gz` (`reference_probe.cpp`, selected
inputs, `reference-query-final.json`, `static-tests-final.log`, `static-controls-final/`,
`indirect-tests.log`, `indirect-controls/`, `codegen-counts.json`, `bound.o`,
`codegen.txt`, build logs and frozen source). Failed discovery/expectation checks
and the metadata-losing intermediate IR are retained. LLVM 18.1.3; canonical
IR/BTF read in place. WK `132432` remains **2,904 admitted / 2,696 complete**;
clock is still first in the [saved ranking](PRIORITY.md).
