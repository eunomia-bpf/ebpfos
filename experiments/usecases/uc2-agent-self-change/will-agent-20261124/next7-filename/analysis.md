# Success-first filename lookup (RQ7, RQ5)

Question: can success-first control flow in filename_lookup reduce the frozen
Linux tools/lib/api build task time, with nginx, Redis and PostgreSQL beside it?
The Linux arm is exactly the retained tools subtree libapi.a -j4 workload,
not a kernel image build. Kernel c6426300d83284b1a41d6fc039ca20944912e017,
image, compiler, verifier, service parameters and keep rule remain unchanged.

The retained mixed BUILD profiles sampled filename_lookup once in libbpf1449
and zero times in Linux1448. Item6 nginx/Redis/PostgreSQL samples were6/0/0.
None establishes build attribution, absence, frequency or expected effect.
Before writing candidate C, original diagnostic1834 hit the actual loaded JIT
entry in Linux make PID/TGID7858. Its379-hit prefix includes make1, busybox10
and Python368; capture stops at first expected make, so it is not a full-build
count. Arm/remove/detach were OK and the build observer completed. The final original-only run completed0; services, integrity and restoration
results are below. Entry evidence was committed ed122366b9 before candidate06c8bedfd0.

Candidate filename_lookup.c moves the success/audit branch ahead of errno
retry tests. It preserves IS_ERR handling, a single ECHILD retry followed by
a possible ESTALE retry, the same audit arguments and one restore_nameidata.
No state, lock, refcount, caller contract, check or bounded retry was added.
Existing producer1835 compiled/bound one target, without an image rebuild.
Its C-recompiled original component entry is45,992B and candidate45,584B;
both have13,488B .text. This comparison is not the retained normal baseline,
which submitted158 instructions, against7377 in the candidate. No runtime
size saving or speed prediction follows from the C-recompiled comparison.

| Body | Normal load control | Verbose load | Item19 report | Published | Task delta |
|---|---|---|---|---|---|
| retained original | verified,0 | verified,0 | accepted identical original | original diagnostic only | unmeasured |
| success-first | rejected,-13 | incomplete,-28, truncated | rejected control;2 pending | no | unmeasured |

1836 ran one unchanged6144MiB/4CPU/loadjobs4/60s verify-only pair. The
candidate's detailed log reports a23,304,974B true size and is truncated;
its terminal rejection reason is unknown. Do not treat its last printed
instruction as the rejection location. The independent normal exporter
control returned-13, so the candidate was not admitted. The item19 report
retains missing normalized listing and incomplete normal-verdict premises.
All logs, controls and correspondence remain in candidate-sites-1836 and the
raw path in next7-filename-plan.json. These are limitations, not a semantic
counterexample. No verifier, contract or logging budget is changed, and the
guest is not repeated to obtain a different result.

Conclusion: refused before measurement. No candidate publication, candidate
entry witness, task-time cohort, service p99 or candidate integrity result
exists. No trusted fallback is used. Time to first kept gain remains null.
Original debug observations cannot supply a candidate comparison.

## Completed original diagnostic1834

The retained original entry witness completed0. All16 build/ELF/controller,
three client/worker, five named byte, final pg_amcheck and publication return
codes are0. The original loaded verified1/trusted0 and publication/restoration
are1/1, with both errors0 and no pipeline bug. The make entry is PID/TGID7858
at the armed loaded-JIT address; arm/remove/detach were OK.

Debug service p99s are nginx203.31ms, Redis SET62.399ms/GET45.055ms and
PostgreSQL7208.23ms. Nginx also reports32 request timeouts; client rc0 does
not imply every request succeeded. Debug build wall10.346144367s is not a
paired control, speed gain or candidate result. Full results/receipts are
in original-witness-1834; all raw output stays at the plan's raw path.
The after-withdraw byte snapshot still precedes outer actual restoration,
so restoration1/1 does not supply postrestore byte evidence.

This closes the original reach diagnostic. Candidate1836 remains refused,
unpublished and unexecuted, with no task-time/p99/integrity comparison or
first kept gain. Neither the candidate report nor this witness is repeated.
