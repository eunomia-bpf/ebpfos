# Original per-CPU template addresses

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Remaining per-CPU addresses use the native section root plus exact field offset, after GS lowering. | **0**. `init_cea_offsets` no longer uses copied map storage for `_cea_offset`; both remote bodies still reject unbounded scalar addition to `percpu_ptr_` (41/42 processed). | Existing valid GS family: **1,024/1,024** separate-native KVM records; byte-identical execution object. Rejected remote bodies never executed. |

Four focused paired loads, only the two original WK `175901Z` prepared bodies;
LLVM 18.1.3, matching fixture-free L1 `3fde97bea`, image `2cb639d4f871…`,
actual WK loader and pre-load authority tables, four CPUs/1 GiB. Only
`assembly.so` differs across 33 paired compiler products. These entry-load
refusals are not WK named-body admissions; WK's next containing full run is
pending. No U full batch or kernel change.

The section offsets are `_cea_offset` **82,040**, `process_counts` **92,936**.
Source-field metadata retains its original variable identity. Template
identity supplies no remote allocation, NULL or lifetime fact; the allocation
producer proof remains open. Annotations **+0 / 1 total**.

Raw **`results/u-cpu-template-addresses-20261011/`** is compressed and retained.
The adjacent [CSV](cpu-template-addresses-20261011.csv) includes four exact
verifier messages, identities, 17 passing host controls, initial host failures
and all 2,048 native/compiled execution records. The differential reuses the
existing private GS carrier (`3e165cbc282b…`); original Linux runs separately
on canonical `b068d04e3e74…`. It checks the preserved GS path, not execution
of the rejected remote consumers or the new template-address path.
