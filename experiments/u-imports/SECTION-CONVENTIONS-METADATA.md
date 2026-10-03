# Section-convention pass: metadata sections (2026-10-03)

The LLVM pass in `tools/componentizer/sections/pass.cpp` removes `.smp_locks`
patch-site records and `.discard.*` annotations while retaining executable
instructions. It runs after U machine imports and before P's instruction
lifter. The original inline-asm form is retained as IR metadata for the
existing KOperation lookup. This is the first section-convention step; it does
not yet select alternatives, lower exception fixups, static keys, BUG/WARN, or
static calls.

The canonical 999-function set used image SHA-256
`65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`
and linked IR SHA-256
`6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`.
Both arms used Clang/LLVM 18.1.3 and the same pinned kernel image in real
four-vCPU KVM guests. The only change to P's pinned source was lookup through
`u.original.asm` metadata. Raw inputs, compiler logs, guest logs, and per
function results are in `results/u-sections-20261003/canonical/`; paired
baseline: `results/m2-canonical-p9185-20261003/coverage.tsv`.

| Arm | BPF objects | Stock-verifier admissions |
| --- | ---: | ---: |
| Baseline | 257/999 | 94/999 |
| Metadata pass | 258/999 | 94/999 |

`down_read_trylock` is the sole changed function: it emits BPF (+1) and then
fails stock-verifier pointer-type checking. There are no compilation or
admission losses. These are synthetic-entry load results, not composed
execution; arena compat isolation is not verifier admission.

The whole-image inventory comparison changed 5,892 `.smp_locks` and 1,715
inline `.discard.*` forms, plus module-assembly annotations. The count of
forms containing a `lock` instruction stayed 6,253, and the 1,693
`.altinstructions` and 926 `__ex_table` forms remain present. `CONFIG_JUMP_LABEL`
and `CONFIG_BUG` are disabled in this canonical image, so their entries are
absent. `python3 tools/componentizer/sections/test.py` and LLVM `verify`
passed. The guest CPU feature flags needed for the alternative pass were
captured in `results/u-sections-20261003/cpu-guest.log`.
