# Filesystem output checks, stale refusal and native restoration

Eight real KVM guests pass 320 fixed jobs, 12,800,000 timed statx operations
and 256 calibration calls. Every call validates returned metadata for the
private regular file, including both mount-ID forms and descriptor/pathname
routes. Data remains readable after unlink, and bad descriptor/missing path
calls preserve EBADF/ENOENT. Per-call mount-ID checks require the requested mask and a nonzero ID;
they are not a second native oracle on each call. Final case CSV values are
2 for ordinary IDs and 2,147,483,651 for unique IDs in every native/compiled
job. All statx job logs agree with separate native Linux. These are bounded application checks, not equivalence for every
filesystem object, flag, request mask, interruption or input.
[All checks](statx-checks.csv), [guest outcomes](statx-completions.csv),
[metadata case rows](../overhead/statx-loops.csv).

All eight normal compiled-copy loads pass: 74 verifier instructions each
under the unchanged million-instruction limit, with 222-byte JIT roots.
[Admissions](statx-admissions.csv). Four compiled guests each reject an invalid
memory probe and the retained real scalar-fault memory body with EACCES;
verifier logs retain `invalid mem access 'scalar'`. That faulty body targets
is_mergeable_anon_vma, not the measured filesystem function. These repeat cold
admission controls and do not demonstrate a new faulty-filesystem rejection
or application work after an active refusal. The stronger existing
[EV19 post-refusal test](refusal-analysis.md) retains its separate scope.

Each compiled guest rejects a stale publication with ESTALE and preserves
version2. Following a forced sleeping-workload failure it restores native
code and completes BusyBox; all eight entry-byte comparisons match. The
fixed statx loops have finished before this final restoration, so no
post-restoration statx-call count is inferred. This establishes code-binding
restoration, not repair of arbitrary application/kernel state. Earlier
fragmentation and ENOMEM after memory-code rollback remain; retained graphs,
old-frame drain and physical reclamation remain unresolved.

Raw: `results/ev-eval-20261016-21/` with original serial output, commands,
verifier logs and per-job CSVs. [Method and tool identities](../overhead/statx-analysis.md).
No new safety mechanism, verifier semantics/budget, JIT or write-authority
change. The inherited 2,048-subprogram cap stays.
