# Pointer-valued stack storage

| Rule / group | Size | Functions newly admitted | Differential test |
|---|---:|---:|---|
| Record-pointer storage domains; retain every native alternative | 11 functions /13 repaired stores;21 /35 examined | 0; WK pending | Not run |
| Complete writer/indirect comparison | 464 functions /3,380 stores | 0 | Source comparison only |

**13 stores in11 functions become data spans; unknown stores577→564.**
The largest unknown-writer barrier remains88 roots reaching1,580 CORE
/14,894 image /853 BusyBox functions.

Whole dereference markers describe pointer-cell contents even when the full
pointee graph has no unique native identity. Preserve every matching cell;
recover no pointee, callable identity or authority. Code stores and callable
loads still mark the whole allocation. Fragments and extent mismatches refuse.

Baseline fails the new positive; candidate passes15 new controls and the full
object-type suite. All464 bodies verify;2,820 pointer identities,199 indirect
field sets and source operands remain identical.
[Complete group, stack descriptions and controls](STACK-POINTER-STORAGE-20261015.csv).
Compiler base63b79539b, LLVM18.1.3; prepared4ba598f642f2,
descriptor7ce3db9fac9d. WK remains704 compiled /91 admitted /78 closed;
acceptance pending. Raw: `results/sc-stack-storage-20261015/evidence.tar.gz`.
