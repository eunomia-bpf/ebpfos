# Cut import identity and LTO BTF names (2026-10-05)

The C++ cut now keeps a copied, BTF-less native candidate body through the
earlier `globaldce` pass. The C++ indirect dispatcher releases that temporary
root after choosing compiled subprograms. Function-address uses take the
matching image's linker-map value while direct calls keep the copied body.
Copied LTO-renamed statics use their actual symbol name in BTF, avoiding a
duplicate FUNC name when the unsuffixed function is a separate native import.

Test: `python3 tools/componentizer/whole_kernel/test_cut.py` passed. It checks
the address identity, copied body across `globaldce`, retention release,
renamed debug symbol and BPF codegen.

Matching-image selected round: `de109b8a1`, LLVM 18.1.3, 17 roots selected
from the recorded missing-extern-FUNC-BTF first failures. Four-vCPU KVM, stock
component FENTRY load. Before and after both compile 13/17 and admit 0/17;
composed/running count remains 0 (no admitted programs to bind). All 13 old
renamed-function BTF lookup failures disappear. The new first failures are
five incompatible native FUNC prototypes, seven missing native VAR BTF names,
and one verifier rejection (`too many different kernel function calls`).
The four extraction failures remain `unavailable_native_import`.

Raw evidence: `results/u-function-identity-20261005/` (`build/stock-loads.tsv`
before, `after3-build/build.tsv`, `after3-build/stock-loads.tsv`, guest logs and
QEMU command after). The intermediate `after2-build/guest.log` shows the
duplicate-name BTF failure before the LTO debug-name correction.

Latest published full canonical result is the separate 1,028-function d93
cohort: 150 compiled and ten admitted in R's prior 1,016-root cut; composed
running remains unmeasured. This selected de109 round does not establish a
change in those full-cohort counts. The 815 unavailable-import roots in the
current d93 projection are still the largest import barrier.
