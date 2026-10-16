# Finite pool checks survive policy changes and code restoration

Six KVM guests pass 60 fixed jobs and every recorded check. Across fixed,
concurrent and fresh post-restoration pool commands, 2,752,512 updates preserve
data/shadow equality, 336 all-buffer fork/COW checks leave parent data intact,
and 882 permission/guard probes fault as expected. Probes cover NOACCESS reads,
READONLY writes and the trailing guard in the first/last pool buffers (only one
buffer for size 1). All observed signals are SIGSEGV. These are bounded cases;
interior buffers' guards are not individually probed. All 4,410 allocations
are freed with zero mappings of their selected user pages and VmLck 0 afterward.
[Guest completions](pool-completions.csv), [checks](pool-checks.csv),
[every access probe](pool-access.csv), [data/resources](../usefulness/pool-cases.csv).

Each compiled guest freshly rejects both the small constant-address BPF probe
and the retained actual faulty `is_mergeable_anon_vma` replacement. The latter
is refused with EACCES for `R1 invalid mem access 'scalar'`, after 9 processed
instructions, while native binding state remains 0. Healthy original/revised
bodies then load successfully. Stale publication fails with ESTALE and leaves
version 2 selected. All six selected-entry byte checks match. Deliberately
terminating a sleeping workload triggers code rollback and fresh pool work
passes afterward. [Healthy admissions](pool-admissions.csv),
[publication/rollback outcomes](../switching/pool-requests.csv).

This run tests faulty-body admission before healthy activation, not refusal
while another compiled body is active; no faulty replacement executes.
The stronger active-refusal plus application-work-before-next-publication
ordering remains [the earlier libsodium result](sodium-analysis.md).
Termination of the sleeping workload is not an executing replacement fault.
Fresh restored-code pools do not establish recovery of effects in old pools.

At small unlocked pool sizes the revised body leaves two extra VMAs while the
pool is live. Ordinary library free removes the selected user pages; this is
not a general VMA-state inverse or physical reclamation proof. The earlier
[late-limit ENOMEM after code rollback](../usefulness/single-user-analysis.md)
remains a counterexample. A single-mm-user snapshot does not prove ownership
or lifetime, and finite native comparisons do not establish full functional
or security equivalence. No verifier/JIT semantics, authority or budget changes.

Raw: `results/ev-eval-20261016-27/`, six successful real KVM guests.
[Exact setup and scope](../overhead/pool-analysis.md).
