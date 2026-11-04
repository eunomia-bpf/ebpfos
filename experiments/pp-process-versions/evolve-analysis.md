# Derive live process views under the update lock, 2026-10-16

RT's new `rt_function_view_evolve` derives a replacement from the current
selection, imports checked exports, selects the result and applies the object
update under one writer lock. Unchanged exports retain their graph references.
Failed preparation leaves the selector untouched; an application callback
which refuses without changing objects restores the old selector and flags.
The existing update API uses the same core and still pins its source before
allocating the backup descriptor.

Separate four-vCPU/2 GiB native and compiled KVM guests pass in
`results/pp-evolve-20261016-02/`. Two BusyBox groups run four paired rounds of
different memory policies. Each has two competing update threads and a reader
on another CPU. The control derives both replacements before publication;
serializing selection alone then loses the first writer's component change.
[Outcomes](../../archive/experiments/pp-process-versions/evolve-data/evolve-outcomes.csv),
[selected graphs](../../archive/experiments/pp-process-versions/evolve-data/evolve-selections.csv).

| Per guest | Stale-base control | Derive under lock |
|---|---:|---:|
| Completed updates | 16 | 16 |
| Lost memory updates | 8 | 0 |
| Wrong requested-policy decisions | 20 | 0 |
| Real split requests | 32 | 32 |
| Shared-alias / private-COW checks | 16 / 16 | 16 / 16 |
| Timed callback calls | 1,048,576 | 1,048,576 |

In the compiled arm, one writer imports allowance or the typed VMA-field
policy; the other reloads an unchanged `to_ratio` scheduler arithmetic graph.
Both completion orders occur. Every successful final table retains both
requested program IDs. The two process groups hold different memory policies
at each round's final rendezvous while the other kernel bindings stay shared.
The native oracle refreshes its single-export view instead of loading that
scheduler graph. The private scheduler export is retained, not invoked; no
new scheduler execution count is claimed.

Eight refused updates per guest preserve selector generation and descriptor
flags: invalid import, missing export, duplicate export and deliberate
no-change callback refusal, each in both groups. All 32 retained-object and 32
fresh-object split decisions then pass; fresh objects also pass 16 alias and 16
COW checks. [Refusals](../../archive/experiments/pp-process-versions/evolve-data/evolve-refusals.csv),
[decisions](../../archive/experiments/pp-process-versions/evolve-data/evolve-policies.csv),
[retained objects](../../archive/experiments/pp-process-versions/evolve-data/evolve-retained.csv).
Each successful round's reader samples both old denial and new allowance:
18,432 native /16,384 compiled reader calls, no invalid window.
[Readers](../../archive/experiments/pp-process-versions/evolve-data/evolve-readers.csv). These bounded observations do not
prove every interleaving or rollback after an object has been modified.

Successful-mode callback-plus-loop medians are 2.178–2.734 ns/call compiled
versus 3.057–3.369 ns native. Allowance is 2.178 versus 3.057 in all four cells;
field-policy private unaligned/aligned and shared unaligned/aligned cells are
2.432/2.432/2.432/2.734 versus 3.369 each. Each cell has 128 windows of 1,024
calls through one loaded policy copy. Maximum windows are 44.806 ns compiled
and 32.803 ns native per call. Selection, composition and rebinding precede
these windows. These are descriptive window averages, not individual-call
tails, syscall costs or causal speedups on the shared host.
[Costs](../../archive/experiments/pp-process-versions/evolve-data/evolve-costs.csv), [samples](../../archive/experiments/pp-process-versions/evolve-data/evolve-samples.csv).

Fresh memory graphs verify at 6/8/18 instructions; the two separately loaded
identical scheduler graphs at 14, all with two functions. Each worker's
sleepable composition manager verifies at 21 instructions/one function.
All five policy/scheduler program IDs disappear after workers and source
handles close. [Programs](../../archive/experiments/pp-process-versions/evolve-data/evolve-programs.csv),
[managers](../../archive/experiments/pp-process-versions/evolve-data/evolve-identities.csv),
[retirement](../../archive/experiments/pp-process-versions/evolve-data/evolve-retirement.csv).
The prior threaded update suite still passes, including the closed-source
descriptor regression and six refused updates per guest.
[Regression](../../archive/experiments/pp-process-versions/evolve-data/update-outcomes.csv).

The retained composition image and all 272 shared objects, bitcode, write
tables and native sites are reused unchanged. All 272 bindings, including 230
scheduler functions, restore;2,062 byte checks and 37 complete compiled
BusyBox blocks match native. This uses that retained set, not RT's later 281
set. The 60-byte ordinary `__split_vma` caller prefix remains identical: zero
additional per-call selection instructions. No kernel, verifier, JIT, budget,
Linux recompilation or whole-image batch. [Shared runtime](../../archive/experiments/pp-process-versions/evolve-data/shared-runtime.csv),
[reuse](../../archive/experiments/pp-process-versions/evolve-data/reuse.csv), [caller](../../archive/experiments/pp-process-versions/evolve-data/call-path.csv).

The first pair, `results/pp-evolve-20261016-01/`, also passes, but all 35 reader
windows see only the old policy. The final fixture waits for a new-policy
window before stopping; product code is identical. An initial host syntax
check found a missing `aligned.h` include, repaired before either pair.
[Attempts](../../archive/experiments/pp-process-versions/evolve-data/attempts.csv). Both raw runs retain source, binaries,
verifier logs and extracts. GCC 13.3, Clang/LLVM 18.1.3 and retained Linux 7.1.8
#6 remain; the inherited verifier limits are unchanged. The header also
compiles as C; the existing C worker executes the refactored update core.
`evolve_report.py` reproduces 15 key tables.

The composing workers remain privileged, as the existing publication service
requires. Each manager belongs to one update owner; import descriptors stay
stable. The callback uses the experimental native VMA owner and its mm locking.
General task-entry routing, automatic attachment, larger private components,
layout migration and arbitrary-object rollback remain open.

After evidence commit `86f7f802d` was pushed, both owned build trees were
removed with no live process references: 612,229,120 allocated regular-file
bytes (583.9 MiB), counted by unique inode rather than net filesystem
reclamation. [Build retirement](../../archive/experiments/pp-process-versions/evolve-data/build-retirement.csv) records both
paths. All 15 generated tables reproduce byte-for-byte after deletion. Raw
and borrowed inputs remain; foreign changes are untouched.
