# Contextual non-null source facts

| Rule / group | Size | Newly admitted | Differential test |
|---|---:|---:|---|
| LLVM non-null source facts; retain all non-NULL storage obligations | 57 stores /20 functions;9 repaired stores in 5 functions | 0 demonstrated; WK pending | Not run |
| Full writer/reader comparison | 464 functions /3,380 stores | 0 demonstrated | Source comparison only |

**Unknown stores 561→552.** `kmem_cache_prefill_sheaf` loses its last ordinary
store refusal; other effects remain. All 464 bodies verify; 2,820 pointer
identities, 199 call-field sets and source operands stay unchanged. Twelve new
controls and the full object suite pass; baseline fails the positive.
[Groups, every store and controls](CONTEXT-NONNULL-SPANS-20261015.csv).

The largest first-refusal group remains 101 integer-decoded address sites
in 32 functions; unresolved producers stay unknown. Saved WK221552 ranks the callback
barrier at88 roots reaching1,580 CORE /14,894 image /853 BusyBox
functions, with704 compiled /91 admitted /78 closed.
The newer [compilation checkpoint](../../archive/history/wk-runs/wk-busybox-open-scope-20261015T003254Z-compile/analysis.md)
has807/1,012 roots (+103/0 losses),123 indirect-call failures; admission/closure
pending, no isolated credit.

LLVM 18.1.3; compiler base `9fef7e234`, prepared `4ba598f642f2`,
descriptor `7ce3db9fac9d`. Raw: `results/sc-argument-domains-20261015/evidence.tar.gz`.
