# Unsigned pair progress

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Prove a halving product rank for unsigned pairs; extract pure, source-contracted mask scans as ordinary scalar helpers | **1 focused original:** `gcd`, both mutable branches and every helper. Next containing WK full run pending. | **4,466/4,466** canonical source results match original Linux IR in a separate stock KVM guest; all five input/guard words unchanged. |

Canonical LLVM 18.1.3; fixture-free L1 **3fde97bea**, image **2cb639d4f871**.
Four CPUs / **1 GiB**; WK excludes these verdicts from its 4-GiB cache.
Baseline and intrinsic-only reject infinite loops (**69 / 61** processed).
Counters alone reach **1,000,001**; independent scalar scans admit the
unrestricted source and every helper in **20,278**, **281** loaded instructions.
The executed generic adapter admits in **22,493**. Final rebuilt source
and execution objects are byte-identical to the measured objects.

The positive mathematical product halves each outer backedge, giving fewer
than 2w backedges. An invariant-mask scan shifts to a permanent zero suffix
in w steps; only its *existing* source `llvm.loop.mustprogress` and absence
of effects exclude that suffix from defined executions. Signed order/shift,
missing equality exit, absent source contract and observable scans are refused.
Decoded TZCNT retains intrinsic semantics until the proof; existing zero-count
lowering expands it afterward. No function-name selection, branch freezing,
pointer fact, source NULL check, kernel change or raised verifier budget.
Annotations **0 added / 1 total**.

The existing generic driver supplies mutable singleton integer wrappers
at their original checked zero offset; padded/multiple-field globals refuse.
Host diagnostics: **135,410** canonical input/state cases, **2,150** TZCNT32/64
values including zero, **1,567** driver pairs and generic rank/refusal controls.
Non-PIC source bitcode initially failed native linking; emission with PIC fixes
it. A wrong guest authority-table path first refuses before verification;
the corrected final load retains that failure.

Raw: `results/u-pair-progress-20261011/` (compressed source, commands, failures
and separate guest outputs); [key CSV](scalar-pair-progress-20261011.csv).
All **33** paired products are recorded; only `assembly.so` and `loop-counts.so`
differ. No own whole-image round ran. The two remote CPU regressions and core
zone allocation/lifetime/phase proofs remain open; boot/BusyBox is untested.
