# Completed global-fragment BTF and result-projection archive

Recorded from `results/v-result-projections-20261010.tar.gz`. LLVM 18.1.3/BPF v3 uses frozen WK prepared functions and selected canonical inputs, extending the earlier [preparation record](v-result-projections-20261010.md). GlobalOpt splits scalar globals but their old debug description still uses the original whole-record type; libbpf discards invalid-sized BTF. The generic ABI repair describes complete unambiguous source fields while retaining the original fragment binding and pointer types.

The [outcome extract](v-result-projections-20261010.tar.gz.outcomes.csv) separates host value/result-description controls, unchanged instruction/code-relocation sections, generic stock loading and final differential comparisons. Corrected `copy_cpu_funcs` independently admits with usable BTF. Generic configure/observe exports admit on canonical Linux 7.1.8 #10; their eBPF execution runs separately on Linux #108 `48cdc9785170`, against native #10. Matching pairs are representative fixture evidence, not execution of the Linux `copy_cpu_funcs` body.

The producer [analysis](../../../experiments/v-verifier/GLOBAL-FRAGMENT-BTF-20261010.md), [CSV](../../../experiments/v-verifier/GLOBAL-FRAGMENT-BTF-20261010.csv) and [BTF lesson](../../lessons/globalopt-fragments-overstate-btf-var.md) preserve exact scoped source, original fallback, initial runner/host-check failures and corrected attempts. Previously published integer-result projection permits selected time-field originals to emit without a new admission claim. Host description checks supply no missing source memory authority.

Current assessment: a compiler-owned metadata repair and scoped admission/differential result. Whole-image attribution needs a later completed WK run; pointer-provenance remains held. No stock budget/semantic change, arbitrary record/pointer proof or whole-kernel execution follows. Earlier preparation-directory disappearance is an owner archive transition, with no DA freed-space credit.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
