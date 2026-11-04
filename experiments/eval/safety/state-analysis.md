# Check the observed and ordinary memory experiments separately

All eight KVM guests complete with zero controller errors and320 successful
fixed workloads, including64 memory samples with data/fork/COW checks. Four
compiled guests each verify the original and revised real memory bodies,
refuse invalid memory code and the same faulty real replacement before
publication, reject a stale request and restore the native entry after a
terminated workload. Raw: `results/ev-eval-20261016-10/`.
[Guest outcomes](state-completions.csv), [checks](state-checks.csv),
[actual admissions](state-admissions.csv).

The four faulty-real admissions report the real verifier's invalid scalar
memory access. These are cold admission refusals; they do not repeat the
[previous24 active-resident refusals](resident-analysis.md). Eight actual
entry-byte snapshots match: the revised target after loaded switching and
native bytes after rollback in each compiled guest. The killed sleep process
is a controller recovery stimulus, not a faulty replacement corrupting state.

The predicate's original/revised JIT sizes remain380/457 bytes and verifier
work137/242 processed instructions, with the million-instruction limit
unchanged. State observations confirm the original's true result for the
shared-pointer branch; changed-policy false returns are intentional. These
bounded observations and workload checks do not prove source equivalence,
arbitrary state preservation or physical retirement. The earlier persistent
VMA failure remains a counterexample to code rollback recovering all effects.
No verifier/JIT check or budget changes. The same partial-native image retains
its inherited2,048-subprogram cap.
