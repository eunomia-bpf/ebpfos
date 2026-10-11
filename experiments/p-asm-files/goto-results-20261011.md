# Results on asm-goto successors

[Counts](goto-results-20261011.csv), [paired observations](goto-results-20261011.cases.csv),
[assembly bodies](goto-results-20261011.assembly.csv) and [core rows](goto-results-20261011.core.csv)
cite `results/p-goto-results-20261011/`, archived as
`results/p-goto-results-20261011.tar.gz`. LLVM 18.1.3; native and canonical
stock-admission guests: Linux 7.1.8 #10; execution guest: 7.1.8 #2, the
previous locked-XOR image. No verifier change or new descriptor.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| General MC asm-goto: omit returned register/flag results only on successors where the source CFG proves the complete result unobserved | **0 measured originals; 1 representative admitted** by canonical stock Linux; whole-image credit pending WK | **1,024/1,024 separate native/eBPF KVM matches**; six related host methods and the additional store-observation control pass |

The representative covers 32/64-bit outputs defined only on the default
successor, explicit SETC, both successors, memory clobbers and subsequent REP
bytes/pointers. No exception is provoked. The previous WK compiler refuses
its unbound output; the candidate lowers it. Returned, stored, PHI-edge and
internally read unbound results remain refused, as do stack changes and set
DF. Multi-instruction fault loads retain their real effects in host controls.
A stale inert-JMP negative control now uses an actual load. Initial missing
inputs and overwritten summary text remain in raw alongside corrected runs.

WK `081925Z` has no compilation losses and compiles `sized_strscpy` and
`_prb_read_valid`. Its prepared `copy_from_kernel_nofault` still stores the
unbound 16/32/64-bit output on recovery successors. Both passes refuse it:
it needs a proved incoming register binding, not a fabricated load result.

All **120** extents run together: **35 lifted / 47 aliases / 38 unavailable**,
five caller variants, no lost definitions. The overlay and candidate tools
are in `.build/p-goto-results-20261011/` for WK's sole full run.
