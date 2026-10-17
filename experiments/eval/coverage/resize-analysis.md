# A retained pool crosses the memory guard and returns

Eight KVM boots pass 80 fixed jobs; each compiled boot installs the existing
339 entries together. All 3,390 healthy copies admit and 6,810 entry-byte
observations match. These are installed/binding observations, not proof that
all functions execute. [Admissions](../safety/resize-admissions.csv),
[entry summaries](../safety/resize-entries.csv). Earlier
[all-entry coverage](linked-coverage-analysis.md) stays separate.

Only the selected memory predicate has removable entry/return counters in
two separate boots. Counts total 1,053,696, with equal aggregate returns, no decode
errors and no recursion skips. Timed parents are pinned to CPU 0; children,
allocation, resizing, fork/COW, probes and cleanup are outside the comm filter.
The other 338 functions are unobserved here. [Totals](resize-totals.csv),
[observations](resize-hits.csv), [observer losses](resize-misses.csv).

Default-locked stages have zero target calls. All six unlocked stages record
native/original true returns; the revised version returns false at 1/8 both
before and after the growth phase, and true at 32/64 with map_count≥128.
Decoded timed calls have one mm user; no direct headroom or anon_vma snapshot
is taken. These are post-call scalar observations, not object-lifetime or
full-call proofs. C Boolean returns use their low byte.
[All stages/zeros](resize-cases.csv), [decoded cells](resize-decisions.csv).
The first buffer survives all six sizes within each mode/command; it is not
one allocation shared by the separate native/original/revised fixed commands.

Raw: `results/ev-eval-20261017-41/`. [Runner](../resize_run.py),
[reader](../resize_report.py), [C client](../usefulness/sodium_resize.c),
[counter](../coverage/resize_hits.bpf.c).
Linux 7.1.8 build 6, four vCPUs/2 GiB, retained context8459 image SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`.
Actual clock readbacks stay TSC; no separate cross-CPU clock proof.
EV39's 339-entry controller/manager, all source objects, write-authority tables,
entry locations and faulty body are unchanged. The original/revised memory
bodies came from the earlier complete-C translation-unit build, emitted BPF v4;
no policy or IR rewrite occurs here. The controller was built by Clang/LLVM
18.1.3; the new client uses GCC 13.3.0 and the counter Clang 18.1.3/BPF v3.
Unmodified libsodium 1.0.18-1ubuntu0.24.04.1 is reused; its prebuilt compiler
is unknown. Healthy logs use stock level 1, negative controls level 2.
The inherited 2,048-subprogram ceiling differs from upstream 256; this run
changes no verifier semantics/budget, product runtime, kernel, JIT or authority.
Other Linux code remains native under the declared boundary. No scheduler
policy or whole-image batch. No build or guest failure precedes these eight boots.
