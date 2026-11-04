# U: canonical-configuration qualifier control

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve user/per-CPU address spaces through primitive/void field walks and global calls | **No gain claimed**; six unsafe admissions corrected. WK measures the next containing full run. | Canonical `__acpi_release_global_lock`: **4,096 pairs + 32 four-CPU rounds**, zero returned-value/byte differences or errors; 8,192 concurrent calls per arm |

Real canonical configuration: Clang 18.1.3, full LTO, pahole 1.31; native
BTF contains source user/per-CPU qualifiers. No metadata fixture or extra
annotation (**+0**, total 1). Before image **ef7172974**: 10 admits / 5 rejects;
after **c6e040983**: 4 admits / 11 rejects. All nine qualified cases reject
with `access user/percpu memory` or `arg#0 has incompatible address space`;
four ordinary reads/calls still admit and two ordinary writes still reject.
All fifteen programs are load-only, and negatives never execute. The separate
original-Linux differential uses valid ordinary memory; it proves neither
qualified-write safety in general nor invalid-pointer fault fidelity.

Raw `results/u-canonical-qualification-20261011/` is compressed and retained.
[Every verifier message](canonical-qualification-20261011-verdicts.csv),
[actual identities](canonical-qualification-20261011-identities.csv),
[differential](canonical-qualification-20261011-differential.csv).
The [canonical-config build and CSV](../../archive/history/wk-runs/wk-typed-store-image-c6e040983.md)
queue this repaired image for WK, with fresh descriptor compilation and
unchanged limits. Qualified global argument emission, phase/construction
proofs and historical unchecked remote-offset regressions remain open.
