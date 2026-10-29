# L2: private components in W2

L2 is done. Patchable functions keep their own components. Inline, noinstr and unpatchable bodies become private copies in their callers or holders. Following those private dependencies never joins callers. A native-only holder or unpatchable entry blocks only its own component.

| Measure | Original W2 | L2 repair |
|---|---:|---:|
| Distinct source members | 22,678 | 22,678 |
| Components | 6,675 | 21,389 |
| Replaceable components | 5,102 | 16,887 |
| Largest component, including private members | 15,553 | 207 |
| Published and restored entries | 2,639 | 5,032 |
| Verified functions | 0 | 0 |
| Trusted functions | 2,640 | 4,200 |
| Native functions | 20,038 | 18,478 |

Every regenerated component contains exactly its root function and its private members: there are zero shape violations. The single native-only inline holder occupies one component. Replaceable components contain 18,372 distinct source members; that structural count does not establish compilation or verification.

The new function totals use the weakest tier across a function's copies. There are 5,170 distinct members with a trusted copy. Of these, 970 also have a native copy and count as native in the disjoint totals above. The remaining 17,508 native functions have no trusted copy. Entry-program counts and private copies are not extra source functions. Trusted coverage increases by 1,560 distinct functions over [original W2](../../wk-whole-kernel/w2/analysis.md).

Native exceptions remain whole components, ranked below by distinct source members. Component counts partition the 16,357 native components; member counts overlap across rows because private copies can occur in several components.

| Native exception class | Components | Distinct members |
|---|---:|---:|
| source extraction refused component | 8,358 | 10,844 |
| component is not replaceable in the discovered image | 4,502 | 5,499 |
| compiler refused component | 3,482 | 4,120 |
| native target resolution refused component | 15 | 25 |

`runtime/link/image_source.py` selects every holder when a shared member changes. All selected holders must compile and bind before it writes their single L1 transaction. A refused or native holder prevents that shared-member update. Initial whole-image preparation records refused components as native and continues with independent components. Tests exercise shared-holder selection and whole-component refusal, including multi-entry objects.

The complete regenerated transaction ran in real KVM with four CPUs and 12,288 MiB, using the frozen W2 kernel image. One L1 entry link published all 5,032 prepared entries. BusyBox ran while they were installed; detach restored all 5,032. Both boots returned zero and emitted `EBPFOS` followed by sorted lines `1`, `2`, `3`. The loader receipt reports return code zero and the function totals above. This establishes the complete prepared transaction and this workload, rather than execution of every kernel function or a per-call performance result.

This replay explicitly preserves W2's trusted mode. Its verified count is zero by configuration. An earlier verify-first attempt hit the frozen kernel's stack guard in argument-access analysis before publication. No verifier safety proof is claimed. The kernel image SHA-256 is `91e37ebdd188e52cd9e37bc48eab2d7063be68e7ffe6111b4f454eed18f84def`, from W2 kernel commit `d1cb4b20aec446408b4648090350a32e4fc9080d`. The compiler uses W2's frozen lowering, driver, packager and modified upstream LLVM BPF code generator at `/workspaces/wk-inputs/w2-unreachable/bpf-codegen` (ELF build ID `9922f082aeebd8f1d61e11919e2c7e12d0bf616c`). [Config](config.json) records the inputs, commands and retained outputs.

Separating components exposed additional whole-image preparation classes. WK's generic private-parameter metadata repair was applied to all 1,171 affected components. Eight previously compiled objects were regenerated; the other outcomes remain native. Unrelated compiler outputs were reused. The compiler now refuses cycles through local calls and function-address references; the complete class contains 596 components. The frozen stack walk had looped on a self callback passed to a native iterator. This refusal retains the whole component natively. Link preparation also checks strong native imports and libbpf's native-data type compatibility. Fifteen components fail final native binding: thirteen incompatible data imports, one missing compiler-helper import and one missing entry. Missing weak imports remain allowed. These rules contain no function-name exceptions and add nothing to a kernel call path.

The first unbounded extraction was killed after a sampled process RSS of 20,313,860 KiB. Refreshing LLVMContext every 512 eligible components allowed the full compilation to finish; that run recorded a maximum child RSS of 3,726,232 KiB. These are different measurement scopes, not a fixed memory bound. A fixture compares emitted bitcode across a context reset. Later ABI, data-import, recursion, callback-cycle and missing-helper load failures remain raw; none is reported as a successful publication.

`make test PYTHON=/workspaces/wk-inputs/w1/venv/bin/python` passes: 1,661 host tests passed, 11 skipped and 100 guest tests deselected; LLVM lit passed 350 tests with 199 unsupported. The real W2 KVM run supplies the execution evidence separately. Raw output is retained under `results/compfix-l2/`, especially `w2-imports/` (both boots, comparison, loader output and tier receipt), `make-test-imports.log`, and `final-summary.json`. [Results CSV](results.csv) keeps the baseline, failures and completed result. V's L5 files were not changed.
