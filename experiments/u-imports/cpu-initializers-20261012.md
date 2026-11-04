# Keep original CPU initializers in pointer-field facts

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retained per-CPU initializers and GS stores contribute to the same original BTF field. | **0**. Accounting only; every effective field remains nullable. | Runtime IR and authority tables are unchanged. The preceding [four-CPU GS differential](cpu-link-preparation-20261012.md) matches 1,024 separate-native records; no new execution claim for this accounting change. |

Exposing a CPU template removes its runtime initializer and preserves that
constant as source metadata. The pointer table previously skipped that
initializer, and before lowering used a separate root pointer fact instead
of the CPU-area field used by GS stores. The tool now reads the retained
constant and uses the matching image's original area/member offset. NULL,
object, poison and pointer-array initializers remain distinct; none proves
a non-null publication or a live destination.

**51 host controls pass**: eight before/after CPU initializer cases, twenty
source-origin cases, five shared-field cases and eighteen GS-store cases.
All input bitcode stays unchanged. Paired scalar, load-authority, write-site
and pointer-authority tables are byte-identical. Six selected real source
queries retain their authority tables too. `copy_from_kernel_nofault` now
records the original `current_task` initializer under
`__percpu_layout.current_task`, offset **81,952**: one initializer, no NULL,
31 unresolved writers in this scoped input, and **effective nullable**.
This is not an image-wide writer or publication proof.

The same core source and its real `copy_from_kernel_nofault_allowed` callee
also emit after the preceding driver repair. Actual matching-L1 KVM stops
at libbpf open: `failed to find BTF for extern 'init_stack' [250] section: -2`.
The retained `init_task` source state contains that unresolved extern; there
is no verifier verdict or execution of this original. Initializers and scalar
authority still do not establish its remaining storage or destination facts.
The first field-tool build lacked the explicit selection-header include;
the corrected build passes before all checks. Its failed log is retained.

Raw **`results/u-cpu-initializers-20261012/`**, [CSV](cpu-initializers-20261012.csv):
frozen C++ sources, selected inputs, paired tables, controls and complete
KVM open failure are compressed. LLVM 18.1.3, fixture-free L1 `35c68d729`,
image `1d1d9af62b94`, unchanged verifier limits. No whole-image batch, kernel
change or read promotion. Annotations **+0 / 1 total**. [WK containing scoped check](../../archive/history/wk-runs/wk-hubs-20261012T013553593767Z.md) at
`177bec5bb` confirms both CPU preparation stops disappear, with six-hub
compiled/own-body/closure delta **0/0/0** and two diagnostic changes. Its raw
is `results/wk-hubs-20261012T013553593767Z/`. Full-image admission, zone dynamic
CPU storage and ring construction/nullability remain open.
