# Native differential results preserve the existing admission boundary

All11 guests pass440 fixed jobs,528 record cases,8,650,752 transactions and
4,224 fork/COW snapshots. Fixed output and per-case record checksums agree
across original/revised native and verified implementations. Original arenas
finish with3 VMAs and revised arenas5, then all release to zero.
[Completions](native-oracle-completions.csv), [checks](native-oracle-checks.csv).

Three verified guests freshly admit the same complete-source bodies at
220/279 processed instructions and pass1,632 entry-byte checks. Each refuses
the earlier injected real faulty body before activation for invalid scalar
access. These are three cold refusals; they add no new active-refusal result.
The runtime's stale-update and native-entry restoration checks also pass.
[Admissions](native-oracle-admissions.csv). These are bounded execution checks,
not proof of functional equivalence on arbitrary inputs.

The initial native-image helper build fails because a copied frozen package
lacks sibling scalar_storage_expression.h. Its completed native aggregate is
reused after restoring the complete original package. No partial image is
booted or counted. Raw failures remain under initial-build/.
[Preparation failure](native-oracle-preparation.csv). This is a host compiler
failure, not verifier rejection. Native images are unverified Linux controls;
their success supplies no extra verified coverage.

Record arenas are gone before rollback in this experiment. It establishes no
new state inverse or kernel-frame drain. The earlier late-limit fragmentation/
ENOMEM counterexample and conservative mm_users snapshot limits remain.
Raw: `results/ev-eval-20261016-17/`. All11 KVM guests use four vCPUs/2GiB
and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0
builds the unchanged C application. Kernel7.1.8 #6 stamps are retained from
the cached build; the two new image hashes distinguish their actual binaries.
The verified arm is partial native Linux with the inherited2,048-subprogram
cap versus upstream256, and unchanged million-instruction limit. No verifier
semantics, budget, JIT or write authority is changed.
