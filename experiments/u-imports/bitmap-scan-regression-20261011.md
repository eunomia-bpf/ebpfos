# Sparse bitmap progress repairs the core-count regression

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Proved progress of a source least-set-bit cursor, before zero-count lowering | **One focused recovery: `llc_count_cores`.** Baseline rejects `infinite loop detected at insn 35`; rule admits the original and both real read helpers, **9,256 processed / 105 loaded instructions**. Next containing WK run pending. | **2,048/2,048** separate-native KVM results and five unchanged packet words; every eight-bit mask, eight high-word patterns, ordered bit contributions and both source exits. |

The source clears every bit below its cursor, exits on a zero word, then
advances past the least remaining bit. The cursor strictly increases; the
source backedge requires it below eight. The generic C++ rule exposes that
proved bound with a redundant counter condition and retains every original
exit and effect. It also checks a merged zero-exit path before accepting a
cursor PHI. There is no function-name case, memory promotion, kernel change,
verifier change or budget increase. Annotations **0 added / 1 total**.

LLVM **18.1.3**; canonical source extracted in place from WK `210138Z`'s
prepared module. Paired products differ only in `cttz.so`. Fixture-free L1
**3fde97bea**, image `2cb639d4f871`, four CPUs / 1 GiB. The original load is
not executed; its two read helpers are retained and independently checked.
The representative scalar source runs against original Linux in a separate
KVM guest, image `b068d04e3e74`. WK owns full-image acceptance.

**Eleven host controls** retain the volatile source effect: two source shapes
bind; nine progress/zero-path/width/direction counterexamples remain unchanged.
The first simple-return differential shape merges the zero exit into a latch
select and remains unsupported, rejecting at 8,193 jumps. The tagged-exit
shape initially exposes a merged cursor path and also rejects; the final
rule proves that path and both guests match. Both failures remain in raw.
An initial replay script also fails with a Python syntax error before KVM;
the corrected script and final paired loads are retained. The final explicit
header-inclusion rebuild is byte-identical to the executed plugin.

Raw: `results/u-bitmap-regression-20261011/`, compressed source, compiler
products, commands, failures, verifier logs and serial output. The
[2,064-row CSV](bitmap-scan-regression-20261011.csv) extracts verdicts, every
host control, every final differential result and image identities; it does
not promote this bounded execution check to a proof of the whole kernel.
