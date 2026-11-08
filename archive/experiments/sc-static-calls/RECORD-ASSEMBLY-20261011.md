# Callback records preserve assembly helpers

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Keep a private callback helper with assembly as a direct dependency in both inlining routes | Pending WK; all nine selected CPU/context compilation-loss caller graphs lose their added assembly sites | Not run |

The selected group includes `kthread_flush_work`, WK `222602`'s sole frozen
CORE compilation loss and a blocker of 9,301 compiled closures. Counts overlap.
Two C++ LLVM queries read canonical IR/BTF in place, materializing only those
nine callers and six named helper dependencies. Both resulting modules verify;
47 helper-introduced assembly sites disappear, every caller keeps its source
assembly count, and all remain at zero indirect calls. Helper bodies and
calls remain real compilation/closure obligations. These are host diagnostics,
not recovered compilation or admission results.

The final plugin builds; static-call and indirect-call suites pass, including
31 compiler controls (9 record, 12 helper, 2 selector, 8 switch). The new record
control checks the retained direct call and absence of imported assembly.
Raw: `results/sc-record-assembly-20261011.tar.gz`; [key data](record-assembly-20261011.csv),
including saved WK first failures and scope/rank rows. Latest completed WK
remains 2,958 admitted / 2,737 closure-complete of 20,965. APIC and clock target
sets retain their unknown source effects. WK alone supplies the next full run.
