# Retained formal storage

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Whole-pointer formal storage; retain every matching view and known input | 98 functions /255 formal-origin stores | 0; WK pending | Not run |
| Complete writer/indirect comparison | 464 functions /3,380 stores | 0 | Source comparison only |

**Unknown stores595→577:** fourteen in `__sched_fork`, four in
`init_dl_entity`; both lose their last unknown ordinary store. The largest
unknown-writer barrier remains88 roots reaching1,580 CORE /14,894 image
/853 BusyBox functions.

Native BTF lacks the first function's FUNC; its whole source formal survives.
Recover its missing storage description without replacing existing containers,
pointer identities or the callable ABI. All2,820 pointer identities,199 indirect
field sets and source operands stay identical;464 bodies verify.

Baseline fails the new positive; candidate passes44 parent controls and the full
object-type suite. [Complete group/input comparison and failures](FORMAL-STORAGE-20261015.csv).
Compiler base8a6410f27, LLVM18.1.3; prepared4ba598f642f2,
descriptor7ce3db9fac9d. Completed WK remains704 compiled /91 admitted
/78 closure-complete, no SC admission loss. Acceptance pending WK.
Raw: `results/sc-formal-span-domains-20261015/evidence.tar.gz`.
