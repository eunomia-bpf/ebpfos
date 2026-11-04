# Integer aggregate result ABI

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve integer aggregate results in an exact compiler-owned caller temporary; retain source and physical result layouts across extraction/linking | Completed WK `132432`: all **25** previously listed candidates newly admitted (three time helpers, 22 `tnum_*`); no exclusive attribution. Scoped stock confirms `ns_to_timespec64`, `tnum_const`. | 4,096 separate native/eBPF KVM pairs; zero differences across six words, including both result words and callee state changes; four exports independently safe. |

WK's completed `110731` has 2,866 own admissions (+10, no losses) and
2,659 closure-complete (+9), with no per-rule attribution. Its CPUID
regression is restored. The largest eligible V ABI cluster has 79 members;
37 first diagnostics are aggregate returns. Three core time helpers and
22 `tnum_*` functions were integer-result candidates at the source cut.
Only the two tabled Linux bodies were compiled/loaded here. WK remains the
only whole-image run. Pointer-provenance and kernel-object write work stay held.

The [completed WK delta/CSV](../../archive/history/wk-runs/wk-20261010T132432Z-delta.md)
reports 2,904 admissions (+38, zero losses). The adjacent CSV joins the 25
original candidates by name to its actual per-function verdicts: all compile,
independently admit and are closure-complete. This is the containing-run
count check; the overlapping partial controls are not added to it. The
remaining gains and later compiler rules are not attributed to this rule.

The C++ rule keeps the existing aggregate values and arithmetic, adds a
void/output-buffer ABI, initializes private padding and scopes each temporary
with lifetime markers. Stock BTF describes its exact extent with `arg:nonnull`.
Existing scalar packets handle the representative's six integer inputs plus
its result pointer. Pointer/float results, escaping/exceptional/musttail calls,
and incomplete or inconsistent descriptions keep their original ABI. No
kernel object authority or verifier rule/budget changes are added.

The two Linux stock loads process 30/10 instructions, with 30/12 translated
instructions and two global functions each. They are never executed.
The representative processes 80, translates 84, and initializes its state
through compiled exports. A prerequisite stock buffer control separately
matches 64 native/eBPF pairs. Host diagnostics match 1,031 pairs, retain eight
unsupported cases, link compatible extracted units with split integer arguments
and results, and reject two incompatible layouts; existing value-debug tests
also pass.

LLVM 18.1.3, BPF v3; canonical stock Linux 7.1.8 `#10` supplies Linux
admission and the separately booted native oracle. Test-run-enabled Linux
7.1.8 `#108` executes the eBPF representative. Kernel identities are in the
[key CSV](INTEGER-RESULT-ABI-20261010.csv); stock limits remain 1,000,000
processed instructions and 8,192 pending paths.

Raw `results/v-integer-results-20261010/`, retained as
`results/v-integer-results-20261010.tar.gz`: `stock/`, `generic-final/`,
`buffer-control/`, `host/`, `value-debug-regression/`, frozen sources and
`derived/` compiler inputs/binaries. Failed constructor, first fragment
control, malformed host debug-removal and LLVM-extract diagnostics remain
alongside the final results. Canonical IR/BTF/images are referenced in place.
The adjacent CSV records verdicts, counts, WK candidates and archive identity.
