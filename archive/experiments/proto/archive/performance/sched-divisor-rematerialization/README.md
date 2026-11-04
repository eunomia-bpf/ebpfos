# Recompute divisor words instead of saving them

Question: can recomputing the normalized divisor's upper/lower words at their
uses remove the two long-lived word spills in `cputime_adjust`?

Setup: rebuild the prior shared-decision component, clone pure word extracts at
cross-block consumers, emit both forms with LLVM18 BPFv3, and obtain their ordinary
JIT code in KVM. Compare the complete native body and caller paths. Check full
quotient/remainder results against separate native execution. No timing study.

Result: ten spill slots become eight; RBP-based spill accesses fall25→16. The
body grows369→373 instructions/1197→1203 bytes, including one additional DIV
push/pop pair. This is a pressure/code-size tradeoff, not a measured speedup.
Both forms match65,536 separate-native arithmetic records; the same135 bindings
publish and roll back without errors. All checks and source effects remain. See [analysis](analysis.md),
[small result table](selected.csv), [every instruction](instructions.csv), and
[exact compiler handoff for U/V/P/RT](handoff.md).

What it teaches: storing two cheap words costs more frame space than keeping
one full divisor, but removing spills can increase instruction count. Use a
register-pressure-aware decision; do not enable this blindly as a speed fix.

Reproduce from the repository root with `run.py --out results/<fresh-run>
--stage build`; then run stages `dump` for forms `shared`/`remat`, `math` for
`native`/`base`/`remat`, and `switch --form remat`, using fresh output. Run
`report.py --out results/<fresh-run>` after those stages. Use at most two guests
at once. Canonical IR, BTF and images are read in place; no owned `.build` tree.
The retained image has its previously raised2048-subprogram cap; no limit is
changed here, and these admissions are diagnostic, not upstream-limit replay.

Finished raw was retired after push and zero readers; [record](cleanup.md).
