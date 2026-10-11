# V core type readback

| Rule / screen | Functions newly admitted | Differential test |
|---|---|---|
| Historical V regression repairs | 0 new; all four remain admitted in WK `145603`; `is_x86_event` remains rejected | No rerun |
| Pushed finite symbol/argument result ABI (`2c52fc231`) | Pending containing WK `175901`; `145603` retains the earlier result failures | Existing mutable/argument representatives: 8,192 separate-native KVM pairs each, zero differences across six words |
| Constant-address specialization and NULL-guard GEP sinking | Withheld: no eligible gain identified | Not run |
| Numeric formatter inputs through pointer-return callees and joined cursor bases | Withheld: one source match (`default_pointer`), but complete preparation retains pointer results in it and its formatter callees | Not run |

WK `145603` reports 17,625 compiled / 2,978 own-body admitted / 2,753 closure-complete, +377/+3/+0 with no losses. Its changed verifier/image context and missing field-authority loader transport prevent isolated rule attribution. The three new admissions belong to `acpi_gpe_set_masked_gpes`, `atkbd_set_force_release`, and `stable_page_flags`. WK `175901` is the sole active full run, with the matching L1 library; its containing compiler boundary and admission delta remain pending.

Scoped diagnostics use WK `115921`'s 115 unsized targets and 85 actual callers: no fixed-global address matches, one stack-buffer call in `get_kernel_gp_address`, whose load is blocked by unresolved `copy_from_kernel_nofault`. The 443 nullable load-message rows yield no matching source GEP-before-guard shape. The numeric input census has 214 pointer formals, five baseline and six early candidate matches. Complete preparation of six touched source bodies first loses that extra match; retaining numeric index observations through joined bases describes it again, but does not remove the pointer-return barrier. No production edit, new fixture, BPF load, differential, or whole-image run follows. The initial incomplete preparation output and duplicate-global LLVM link failure are excluded; the final baseline is rerun after its source producer completes.

Raw: `results/v-core-types-screen-20261011/`, compressed as `results/v-core-types-screen-20261011.tar.gz`. [Key CSV](CORE-TYPE-SCREEN-20261011.csv) retains selected WK verdicts, all numeric-census formals and prepared-header results. Canonical IR/BTF/images were referenced in place. Prior differential evidence remains in [finite result ABI/CSV](FINITE-SYMBOL-RESULTS-20261011.md).
