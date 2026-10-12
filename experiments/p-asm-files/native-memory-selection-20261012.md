# Native memory boundaries

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Import three public memory dispatchers; retain three source aliases and two internal fallbacks | 0 claimed; declared set 174 → 169 | Source/retained ELF checks only; SC/WK registration and KVM pending |

[Mappings and counts](native-memory-selection-20261012.csv) apply the prior
[ELF/source finding](native-symbols-20261012.md) to the live declared set.
`SYM_FUNC_ALIAS_MEMFUNC` and the original declarations establish the three
aliases. `SYM_FUNC_START_LOCAL` and the original `ALTERNATIVE` branches keep
`memcpy_orig`/`memset_orig` inside their FSRM/FSRS dispatchers. No direct
fallback import is proposed. Preserve byte spans, destination-return identity,
overlap for `memmove`, and the signed `int` value of `memset`.

The five declaration removals leave every other entry intact and retain the
first six registered boundaries. No compiler transformation, new raw-results
directory, guest, execution, registration or whole-image run accompanies this
selection correction. SC resolves missing memory prototypes and checked return
contracts before registration; WK owns admission and closure measurement.
