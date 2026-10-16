# Faulty admissions leave healthy code serving independent callers

Eight KVM guests pass 80 fixed jobs and every recorded check. Across fixed,
concurrent, refusal and fresh recovery commands, 690 worker executions perform
11,304,960 measured and 2,826,240 excluded warm-up updates. All 14,490 fork/COW
checks preserve parent data, all 4,140 NOACCESS-read/READONLY-write/guard probes
receive SIGSEGV, and all 690 allocations are freed. Data matches its shadow;
selected user pages have zero mappings and VmLck is zero afterward.
[Completions](exec-completions.csv), [checks](exec-checks.csv),
[every probe](exec-access.csv), [data/resources](../usefulness/exec-workers.csv).

Five compiled guests each reject one cold and six active actual faulty
`is_mergeable_anon_vma` bodies: five cold refusals plus 30 active EACCES refusals for
`R1 invalid mem access 'scalar'`, after 9 processed instructions. The small
constant-address probe is separately rejected. Healthy bodies admit without
changed rules. [Healthy admissions](exec-admissions.csv),
[active refusal outcomes](exec-refusals.csv). The counted guest observes
164,000 active-body calls in each of its six post-refusal commands, from five
unlocked workers; locked workers add zero selected-entry calls.

After active refusals, fresh worker groups complete 4,915,200 measured updates,
1,228,800 warm-up updates and 6,300 COW checks before another successful
publication. Fifty entry-byte checks match. [Work intervals and next publication](../switching/exec-refusal-work-order.csv).
The controller orders admission, entry check, application command and next
selection; the extract excludes publication during each command. It does not
supply separate admission begin/end timestamps or test a refusal during one
worker's measured batch. Workers and allocations are fresh after each refusal,
unlike the earlier [same-allocation continuation](balanced-analysis.md).

Stale publication fails with ESTALE. SIGTERM of a sleeping workload triggers
code restoration, followed by five fresh groups' 819,200 measured updates.
This is code restoration and finite application continuity, not recovery of
old effects, execution of faulty code, security equivalence or physical
reclamation. Earlier [ENOMEM after code rollback](../usefulness/single-user-analysis.md)
remains; a single-user field snapshot does not prove ownership/lifetime.
Raw: `results/ev-eval-20261016-31/`.
[Setup and partial-native limits](../overhead/exec-analysis.md).
