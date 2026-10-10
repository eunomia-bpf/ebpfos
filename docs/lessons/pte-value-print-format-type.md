# A PTE value's integer type must match its print format

The first [PTE A/D prototype](../../experiments/proto/pte-access-dirty-rearm/README.md)
build stopped before KVM: `%llu` expected `unsigned long long`, but
`pte_val(original)` had type `pteval_t`, an `unsigned long` in the frozen
x86-64 `arch/x86/include/asm/pgtable_64_types.h`. Equal integer width does
not make the C types interchangeable for format checking. Casting only
the printed value to `unsigned long long` fixes the diagnostic without
changing the PTE operation. No warning flag was disabled.

The README analyzes `results/px3-pte-access-dirty-rearm-20261010-01/`
and the subsequent `...20261010-02/` KVM run. Its adjacent
[CSV](../../experiments/proto/pte-access-dirty-rearm/measurements.csv)
retains the original diagnostic and failed make command; compressed raw
retains original source and frozen headers. The first build supplies no
execution result, and this type fact adds no compiler/verifier rule.
