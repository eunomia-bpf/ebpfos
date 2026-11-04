# Register result equations across word/tail arithmetic

[Counts](register-alignment-20261011.csv), [all 120 extents](register-alignment-20261011.assembly.csv),
[scoped verdicts](register-alignment-20261011.scoped.csv), [paired cases](register-alignment-20261011.cases.csv)
and [failed controls](register-alignment-20261011.trials.csv) cite
`results/p-register-alignment-20261011/`, compressed to
`results/p-register-alignment-20261011.tar.gz`. LLVM 18.1.3; the scoped compiler
uses WK `111520Z`'s saved pipeline. Canonical stock admission/native image:
Linux 7.1.8 #10; execution/scoped-load image: retained locked-XOR Linux 7.1.8 #2.
Limits unchanged.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Normalize modular ADD/SUB, byte GEPs, constant scaling, alignment masks and quotient/remainder arithmetic at each SSA induction leaf. Preserve edge-specific facts and narrow-count obligations. | **0 originals gained; 1 real assembly auxiliary newly compiled:** `rep_movs_alternative`, aggregate return → scalar remaining count, **146 instructions**. Its KVM load stops before the body at an unknown-size pointer prototype; admission unmeasured. WK's next containing run must measure the gain. | **1,024/1,024 separate native/eBPF KVM matches**, canonical stock family admission (**5,939 processed instructions**); 14 host controls and three related methods pass. The preceding compiler fails the new positive host control. |

All **120** extents translate together: **35 lifted / 47 aliases / 38 unavailable**,
five caller variants; no lost definition. Only this helper's result signature
changes. Both pointer outputs are reconstructed from their own input bases and
the returned count; actual loads, stores, REP operation and recovery edges remain.
The two other requested hubs already compile; nofault-copy's unbound incoming
register remains V's current barrier. WK `081925Z` has four U-owned admission
losses and no P-owned loss in its [corrected named delta](../../archive/history/wk-runs/wk-20261011T081925Z-full-delta.md).

The successful family checks scalar alignment offsets, straight-line word-copy
steps, counts 0–95, both pointer displacements, remaining bytes and whole-buffer
hashes. It does **not** establish fault recovery, pointer masking or REP-loop
admission. The protected-copy and plain-REP controls retain their actual KVM
rejections; increasing a fixture buffer did not repair the loop proof. The finite
word-step sequence is test source, never a compiler cap on Linux. Overlay/tools:
`.build/p-register-alignment-20261011/`; no separate whole-image compile/load run.
