# Case study 2, the agent loop: result (RQ7, RQ5)

## Current result, 2026-11-26

The latest cohorts are complete as attempts: async1792 has ten successful
arms and is withdrawn (2/5 faster, median paired delta +2.066878986s);
sync1793 is incomplete (eight successful arms, final two boots failed before
the workload at QMP negotiation) and is not repeated; ID-map1794 has ten
successful arms and is withdrawn (4/5 faster, median paired delta -1.708308873s).
Its pair03 is +7.472688362s, so it fails the predeclared all-five-faster rule.
There is still no kept gain and no observed time to first kept gain.

The full results, per-arm service p99/errors, byte/integrity return codes and
publication/restoration receipts are in
[next4 async1792](next4-postdefect-timing-result/1792/analysis.md),
[next4 sync1793](next4-postdefect-timing-result/1793/analysis.md), and
[ID-map1794](next5-idmap-inline/cohort-1794/analysis.md).
Nginx timeouts are retained: async control56/candidate24, sync8/15 across its
eight complete arms, and ID-map8/43. Candidate ID-map pair02 PostgreSQL p99
is14224.991ms. Clientrc0 does not erase those request errors. The named
after-withdraw byte snapshot precedes outer restoration and does not prove
post-restoration bytes; actual restoration is a separate loader receipt.

Hardware witnesses1786/1787/1788 observed1194/1/3 actual entries respectively
in one full build each (make1 each), rather than registered-program counters.
Direct kernel calls can leave run_cnt0, so earlier zero-based absence claims
are superseded. Neither sampler shares nor witness counts estimate speedup.

The lower sections retain the earlier rounds and their old keep rules. Their
counts and pending statuses are historical. The current inventory is
[versions.csv](versions.csv), plus the five allocator proposal records in
[pending-versions.json](pending-versions.json). In particular,1701's W2
component was in sibling case4-database while the build stayed in case4-build;
its build delta is not evidence that the scoped build executed that component,
and publicationrc1 is retained. It is not a kept case2 gain. Source-only W2
corrections do not replace this missing execution evidence.

Case2 remains incomplete as a positive case study. Linux1448 and libbpf1449
profiles exist, but there is no successful matched candidate timing cohort
for the Linux subtree. Original-only lruvec diagnostic1824 subsequently observed a make task at the
loaded entry before candidate C was written. Producer1827 compiled the wrapper
expansion, but1828 rejected it (-22 offset_bounds at74), so it was never
published or timed. The [proposal report](next6-lruvec/analysis.md) retains the
original control and every unresolved premise. Original1824 has now completed0: build/ELF/three client+worker/five named byte
snapshots/finalpg_amcheck all0, verified1/trusted0 and publication/restoration1/1
with errors0; these are instrumented execution diagnostics, not a gain. No completed cohort is repeated or excluded
for contention. No paper, benchmark setting or image is
changed by this reconciliation.

A coding agent worked inside a guest build loop: it read a real build profile,
wrote new C versions of kernel functions on that profile's hot path, compiled
each with the existing producer, took each one's item 19 site report before
running it, published the admitted ones into the build's own cgroup scope, and
kept or withdrew each by the measurement.

## Earlier-round counts

| Outcome | Count | Versions |
|---|---:|---|
| proposed | 14 | kernel-init-unroll4; atime-filter-order r1/r2/r3; stat-output-merge r1/r2/r3; clockevents-compact-fallback r1/r2/r3; filemap-retry-reset r1/r2/r3; **w2-request-lease** (31 entries) |
| refused | 10 | 7 by the ordinary verifier with the site check agreeing, 3 that passed the verifier but were refused by the item 19 site report |
| executed | 3 | atime-filter-order-r3, stat-output-merge-r3, clockevents-compact-fallback-r3 |
| kept | 0 | — |
| awaiting its arm | 1 | w2-request-lease: item 19 ran as job 1653 (31 functions x original and w2, one guest); its lease arm (1654) died as a named bug, and job 1683 measures **publication** of the 11 admitted entries on the build workload without the lease |

The 13 single-function versions above are the earlier loop. The 14th,
`w2-request-lease`, is the multi-component one this item asks for: 31 packaged
entries carrying one request's identity from the socket receive path through
wake, scheduling, page cache, block submission and back out through transmit,
with `sched_rq_cmp` ordering the block queue by it.

Its site check has now run (job 1653, all 62 requests returned, paired through
`inputs/plan-000/origins.json` rather than by order): **11 of the 31 candidates
verify, 19 are rejected, and 1 does not load at all.** Six of the 19 lose a
verdict their original function had, so as packaged this is not a set that can
be published whole:

| Function | original | w2 |
|---|---|---|
| try_to_wake_up | verified | rejected |
| pick_next_task_fair | verified | rejected |
| sk_alloc | verified | rejected |
| blk_mq_sched_dispatch_requests | verified | rejected |
| attempt_merge | verified | rejected |
| bio_attempt_back_merge | verified | rejected |

Ten functions verify on both sides and five reject on both. `bio_reuse` looks
like a gain but is not one: its original arm failed to load (`load_error -28`,
ENOSPC) and the record's `incomplete` label is only the default when no status
field is written. `__tcp_transmit_skb`'s w2 object cannot load because
`batch_units.cpp:239` names a cloned literal after `getSourceFileName()`, which
for a projection unit is the transient staging path
`.../raw/cross-policy-W2receive-1626k/projection/new/net/ipv4/tcp_output.c`.

The timed arm (job 1654) **died and was killed as a named bug**, so the
11 admitted entries have no measured task time yet; its row in `versions.csv`
reads `pending` and its `first_kept_gain_seconds` is empty, which means
"not measured", never "no gain". The full per-function table is in
`experiments/usecases/cross-component-policies-20261124/analysis.md`.

### Why job 1654 is a bug, not noise

Every **control** arm returned 0. Every **candidate** arm reached
`COMPONENT_PHASE before-publication` and then hung to `guest console inactive
for 600s`; `build-controller.rc`, its `.stdout` and its `.done` were never
written and no `run/` was exported. The isolation is one flag: job 1647 ran the
same `--switch-application build` with the same package and 2048 MiB and **no
`--build-lease-ms`**, and its candidate finished. So the lease path is the
cause, and it matches the layout verdict: `layout-classes-w2.json` says
`task_struct` needs the `epoch` strategy (2624 vs 2560 bytes), and
`task-lease-epoch/README.md` states that its `dup_task_struct`/`free_task`
hooks "are written but nothing calls them".

The lease cannot be repaired without an image change: the adapter needs
`CONFIG_LINK_MIGRATION`, which the frozen configuration does not define, so it
compiles to stubs. Under the freeze the arm is therefore re-run either once
**without** `--build-lease-ms` (which measures publication, not the lease) or
after the freeze lifts.

Some of what 1654 was killed before settling is already known from the
candidate's own publication output: it published `__x64_sys_prctl` as a
**trusted** entry (`loaded __x64_sys_prctl trusted 8 12892`) and reported
`functions verified 11 trusted 19 native 0 pipeline_bugs 1 refused 0` = 31,
matching item 19's admission exactly.

`proposals-report.md` lists every version with both verdicts and its jobs.

## The executed arms

All three executed versions ran the same workload: **the libbpf build** —
not the Linux subtree build the item names, because the data disk carries no
kernel source (see the last section) — as `make -j4` over 21 C files in the
restored `tools/lib/bpf`, in 30 s service windows beside nginx, Redis and
PostgreSQL in a 4 vCPU / 2 GiB Native guest, the candidate published into the
build cgroup before the build started.

| Version | Jobs | Pairs | Median paired task time | nginx p99 (original / candidate) | PostgreSQL p99 (original / candidate) | Integrity |
|---|---|---:|---|---|---|---|
| atime-filter-order-r3 | 1612, 1614 | 1 + 5 | 1.0022 (+0.075 s), 2/5 pairs faster | 26.34 / 800.65 ms (1612); 320.78–1200.0 / 94.96–605.34 ms (1614) | 103.517 / 103.415 ms (1612); 109.1–198.0 / 108.5–149.8 ms (1614) | every arm: build 0, ELF 0, pg_amcheck 0, four byte phases 0 |
| clockevents-compact-fallback-r3 | 1533 | 1 (both arms timed out, 600 s) | no complete pair: queue rc 0, both arm rc 1, guests silent after task/controller/nginx/database reached 0 | 416.21 / 855.35 ms (diagnostic) | not available | final integrity unmeasured (Redis completion absent); candidate verified 1/trusted 0, linked 1, restoration unobserved |
| stat-output-merge-r3 | 1527, 1623, 1624 | 1 + 5 + 5 | 0.9903 (−0.311 s) then 1.0096 (+0.303 s), 3/5 then 2/5 faster | 8.23 / 8.64 ms (1527); 47.8–891.9 / 102.7–491.1 ms (1623); 26.4–876.1 / 172.9–946.7 ms (1624) | 79.647 / 84.921 ms (1527); 90.6–137.2 / 83.2–170.4 (1623); 98.1–109.6 / 120.9–129.6 (1624) | same: all arms zero on build/ELF/pg_amcheck and on every byte phase |

In every candidate arm the version loaded in the **verified** tier
(1 verified, 0 trusted), was published to `case4-build` and restored, with
published/restored entries 1/1 and publication, restoration and pipeline
errors 0. Item 19 stayed report-only (OPEN47): a pass admits a version to run,
it does not prove equivalence. Execution witness job 1603 separately observed
216 finite entry hits of the atime candidate in real compilation processes
(as, gcc, mv, sh, fixdep, rm, make), including a final hit in a task whose
`comm` is `make`.

## Why nothing was kept

The two cohorts of the stat version disagree in sign at the same magnitude
(−0.311 s then +0.303 s), and the atime version's median is +0.075 s. In both
cases the arms' own build-time spread (standard deviations 1.1–1.8 s) is four
to six times the paired median, so at this cohort size the observed
differences are not separable from host and workload variance. The decision
rule for the stat version was fixed before reading its confirmation cohort
(`confirmation-1624-plan.json`) and applied as written.

## What the loop does and does not show

- It shows the mechanism end to end for the two versions that completed a
service and integrity cohort, and partially for the third: a version written from a profile,
  compiled by the existing producer, admitted (or refused) by the existing
  checkers, published into one cgroup scope while the build ran, executed, and
  withdrawn on its own numbers — with every arm's services error-free and its
  four byte phases and pg_amcheck zero.
- It does not show a gain. The time to the first kept gain is unobserved; its
  start is the first producer, job 1452 (2026-11-24 20:16 UTC). The clockevents
  version's single pair produced no complete cohort (both arms timed out at
  600 s), so its local 8.636 -> 10.792 s task times are retained as
  observations, not as a comparison.
- The task-time figures are alternating sequential pairs on a shared host, not
  an isolated-host measurement. That the candidate always served the same
  workload as its control is not an assertion: every arm in the atime
  five-pair cohort produced the **same library, byte for byte** —
  1,975,704 bytes, build rc 0, ELF rc 0, in all ten arms
  (`20261125-will-agent-atime-five-pairs/pair-*/build-metrics.json`). The arms
  differ in which version served the build, not in what the build made.

## The workload the item names, and what the guest can actually build

Item 1 names "the Linux subtree build from the kernel source on will and the
libbpf build, with nginx and PostgreSQL beside it". The second half ran; the
first could not, and the reason is in the data disk's own manifest:

```
"source": "tracked userland libbpf and tools build/include support only;
           no kernel boot/source checkout"
"kernel_build": false
"linux_tools": true
```

So the guest has **no kernel source tree**. The `--build-workload linux`
option is not a kernel subtree build either: it compiles
`tools/lib/api/libapi.a` (2 `.c` files) instead of libbpf's 21. Both are
"Linux tools" builds, neither is a kernel subtree.

| Buildable in the guest | Sources | Used |
|---|---:|---|
| libbpf (`tools/lib/bpf`) | 21 `.c` | all executing cohorts |
| `tools/lib/api` (`--build-workload linux`) | 2 `.c` | not yet |

Consequence, stated rather than glossed: every measured comparison in this
case study is a libbpf build. A kernel subtree build needs kernel sources on
the data disk, which is a change to `inputs/workloads/compilation` and not a
change to any source version. Until then the case study reports a userland
C build, not a kernel tree build, and `case2-result.md` says so in its first
paragraph instead of borrowing the item's wording.

## Integrity coverage in the switch arms (checked, not assumed)

Item 1 asks for "the services' p99 and data integrity". For the switch path
that 1654 uses, each of the three services has a check, and each check is on
the real object rather than a request count:

| Service | Check | Where |
|---|---|---|
| nginx | fetch the served file at each phase and `cmp` it against the source bytes | `/case4-integrity.sh`, `http-integrity-rc` |
| nginx (peer file) | same for the second static file | `http-peer-integrity` |
| Redis | a value written before publication must read back **identically** after | `redis-integrity`, `cmp` of expected vs read |
| PostgreSQL | `pg_amcheck --heapallindexed --parent-check --jobs=4` with `--install-missing`, after clients finish and before shutdown | `application_launch(..., postgres_integrity=True)` for the database arm |

`pg_amcheck` is enabled only when the database arm is launched with
`postgres_integrity=True`, which the switch path sets
(`postgres_integrity=app == 'database'`); the earlier single-function cohorts
also recorded it, and every one of them reported 0.

## Cross-check of this report against its own ledger

The counts above and `versions.csv` were written separately, so they were
checked against each other rather than trusted:

| Ledger fact (14 rows) | Count |
|---|---:|
| `normal_verdict=rejected` | 7 |
| `normal_verdict=verified` and `site_verdict=rejected` | 3 |
| `normal_verdict=verified`, `site_verdict=open`, `published=true` | 3 |
| awaiting its arm (`pending_arm`) | 1 |

So refused = 7 (verifier) + 3 (site check on a verified version) = **10**, and
executed = **3**, which is what the earlier table says. The claim that the
verifier-refused seven also had the site check agree is true of all seven.

The "loaded verified, 0 trusted" claim is likewise read from a record rather
than repeated: `measurement-1612/result.json` carries
`candidate_publication: {linked_entries: 1, restored_entries: 1,
publication_error: 0, restoration_error: 0, execution_tiers: {trusted: 0,
verified: 1}}`, and `measurement-1623` states the same for every candidate arm
in its cohort.

One place the earlier table was imprecise and is now stated correctly: the
3 published versions carry `site_verdict=open`, not "passed" — item 19 is
report-only, so an open site record means "admitted to run", not "proved
equivalent".

## The W2 candidate breaks TCP receive (job 1683, USECASE 2026-11-25)

The five-pair arm without the lease got its first candidate arm to publish all
31 entries and run the whole workload - and the kernel then reported, twice,

    TCP recvmsg seq # bug: copied 0, seq 4D1BD910, rcvnxt 4D1BDA1E, fl 0
    WARNING: at bpf_prog_c8616ad16dd2f800_tcp_recvmsg_locked+0x3a9/0x1000
    [generated-elf], CPU#0: busybox/2420
    ...
    TCP recvmsg seq # bug 2: copied 0, seq FB04E32B, rcvnxt FB04E346, fl 0
    WARNING: at bpf_prog_c8616ad16dd2f800_tcp_recvmsg_locked+0x45f/0x1000
    [generated-elf], CPU#2: redis-cli/2419

This is Linux's own check in `tcp_recvmsg_locked` (`net/ipv4/tcp.c`), reached
because the *compiled* body ran as the live receive path. It is not a harness
artefact: the guest kept serving (nginx 16398 req/s, redis GET 33281/s,
pgbench 843.79 TPS with failed transactions 0, from this console) but the
sequence accounting was wrong, and the guest then failed to reach
`CASE_REALTIME_END`, so the arm is recorded as `guest incomplete`.

**A number in an earlier draft of this paragraph was wrong.** I first wrote
"nginx 10348 req/s ... pgbench 626.76 TPS". Those are the numbers of a
*different* arm: `pair-00-image.worker.log` (nginx 10348.02, pg 626.76) is the
pair's **control** (`switch-workload.json: package = null`), while this console
- a **candidate** arm, `linked 29`, the one that WARNed - reports 16398 req/s
and 843.79 TPS. Quoting the control's throughput as the candidate's would have
made the candidate look ~37% slower than it was; corrected here from the console
itself (`results/kvm-fast-export-20261125/142251-2089480`).

### Why this run loaded it trusted, and what that means

The package sends `tcp_recvmsg_locked` as `auto` (try verified, fall back to
trusted). In this run the verified body was **rejected**:

    verified rejection  tcp_recvmsg_locked  -13
    The function _printk with variable args is unsupported.
    invalid access to memory, mem_size=744 off=1407 size=1
    R12 min value is outside of the allowed memory range

so the loader used the trusted body (`loaded tcp_recvmsg_locked trusted 87
4663`). That trusted body is the compiled object's own bytes, and it is the one
that WARNed.

**Correction to an earlier draft of this section.** I first wrote that item 19
had paired this function `verified/verified`. It had not: the item 19 replay
(job 1653, `raw/w2-sites-20261125/native/load-000/verdict/verifications.json`,
paired through `inputs/plan-000/origins.json`) records

    tcp_recvmsg_locked-original  rejected  -22
    tcp_recvmsg_locked-w2        rejected  -13

so this function was always one of the 19 rejected entries, never one of the 11
admitted ones. The -13 message in the live run (the `_printk` vararg, `off=1407`)
is the same rejection item 19 already recorded - the loader simply fell back to
trusted at publication time, which is what the rejection means for a trusted-tier
function.

### What this changes in the case-2 story

- The 11-entry admitted set cannot be published as one candidate: at least
  `tcp_recvmsg_locked` is functionally wrong even when its own proof passes.
- A site verdict is necessary but not sufficient - the item-19 check says a
  version may be *loaded*, not that it computes the right thing. Here the
  functional check was Linux's own TCP sequence assertion, and it failed.
- The measurement that would have caught it (task time, service p99) needs the
  workload to finish; the WARN is what stopped it.

### What the WARN did to the arm

The three clients all finished (`nginx.client-rc 0`, `database.client-rc 0`,
`redis.client-rc 0`) and their servers kept serving - but the guest then never
reached `CASE_REALTIME_END`: the console stops after the clients' output, the
kernel is `Tainted: [W]=WARN`, and the job ends `guest incomplete` at the
600 s console timeout. So the candidate arm's *publication* is complete and its
*live window* served the workload; what it could not do is shut down cleanly
after its own receive path had corrupted TCP sequence accounting twice.

The other four pairs of this cohort would repeat the same defective candidate,
so the cohort cannot yield a task-time comparison; the finding above does not
depend on them.

### Five independent boots reproduce it (USECASE, 2026-11-25)

The same W2 package was published into five separate guests, from five different
runs (all `linked 29` of the 31-entry publication):

| console | booted (UTC) | `TCP recvmsg seq # bug` | reached `CASE_REALTIME_END` |
|---|---|---|---|
| `results/kvm-fast-export-20261125/124407-2026567` | 12:45:57 | 1 | no |
| `results/kvm-fast-export-20261125/142251-2089480` | 14:22:51 | 2 | no |
| `results/kvm-fast-export-20261125/143454-2092159` | 14:36:57 | 3 | no |
| `results/kvm-fast-export-20261125/145144-2098217` | 14:53:43 | 3 | no |
| `results/kvm-fast-export-20261125/150346-2100714` | 15:05:41 | 3 | no |

Every one loads `tcp_recvmsg_locked` as a trusted body (both the 87-instruction
and the 175-instruction object appear, `4663` bytes each), every one WARNs, and
no boot of this package has ever reached the end of the realtime window. So the
defect is deterministic in the candidate, not a fluke of one guest: five boots,
five WARNs, zero clean ends. The WARN's own numbers differ per boot
(`copied_seq` lagging `rcv_nxt` by 270, 27, ... bytes), which is what a wrong
sequence update looks like rather than a fixed bad offset.

This also settles the counting question: case 2 does not need another pair run
to establish the defect, and none of the five was a re-run of a completed
cohort - each is a distinct publication of the same package.

### Job 1683 was stopped after its first pair

Pair 0 completed: the control arm finished and the candidate arm published all
31 entries and served the workload before its WARN tainted the guest. Pairs 1-4
run the same candidate object, so they can only reproduce the same TCP WARN and
the same 600 s stall; the lane was released rather than held for four
confirmation runs of a defect already captured in the console log. Nothing is
reported from the unrun pairs, and pair 0 is reported exactly as measured.

### The WARN is stock code inside the compiled function

`net/ipv4/tcp.c` is unmodified in this tree (`git status` clean for it), and both
`WARN(before(*seq, TCP_SKB_CB(skb)->seq), "TCP recvmsg seq # bug ...")` and the
`"TCP recvmsg seq # bug 2"` sit inside `tcp_recvmsg_locked` itself - lines 2656
and 2731/2746 of that file. So the assertion is not an outside observer
disagreeing with the kernel; it is the function's own invariant, checked by the
function's own code, failing because the compiled version of that same function
advanced the copied sequence wrongly. A body that computes the right answer
passes it; this one does not.

The honest limit of the claim: the WARN names the corrupt *state* (copied_seq
behind the queue head) and the program that produced it, not the instruction
that got it wrong. I have not disassembled the 175-instruction body to name the
one bad update, and the five boots disagree on the size of the lag (270, 27, ...
bytes), which fits a miscomputed offset or a missed update rather than a fixed
constant. What is established is deterministic and sufficient to withdraw the
version: five boots of this candidate, five WARNs from its own receive path,
zero clean ends. Runs that serve the same workloads with no package published
never emit this WARN, but they never load a compiled `tcp_recvmsg_locked` at all
(`grep -c tcp_recvmsg_locked` = 0 in e.g.
`results/kvm-fast-export-20261125/050633-1707189`), so that is a weak control:
they show the native receive path is fine, not that a *different* compiled
version would be. What the five boots establish is the candidate's own
behaviour, and that is what the withdrawal rests on.

### The five pairs separate cleanly: every candidate failed, every control passed

The runner its own `windows.csv` labels each arm, and the raised error names the
failure exactly, so the split does not need interpretation:

| pair | control (`package: null`) | candidate (W2 package) |
|---|---|---|
| 00 | rc 0, nginx 10348.02, pg 626.76 | rc 1, `RuntimeError: run guest incomplete` |
| 01 | rc 0, nginx 5761.70, pg 316.16 | rc 1, `guest incomplete` |
| 02 | rc 0, nginx 8849.57, pg 495.76 | rc 1, `guest incomplete` |
| 03 | rc 0, nginx 12870.65, pg 793.86 | rc 1, `guest incomplete` |
| 04 | rc 0, nginx 9501.30, pg 466.15 | rc 1, `guest incomplete` |

Five candidates, five `guest incomplete`; five matching controls, five clean
exits with full service metrics. The cohort finished on its own (the parent
runner outlived my earlier `kill` of the pueue wrapper, so all five pairs ran). The failure is raised by
`tools/kvm_guest/__init__.py:398` (`if b'RT_COMPONENT_COMPLETE' not in body:
raise RuntimeError(label + ' guest incomplete')`) - i.e. the guest never printed
its completion marker, which is the direct consequence of the TCP WARN tainting
the kernel and the console then going quiet for 600 s.

So in this cohort the control arms are not a task-time baseline to subtract from
- they are the proof that the same workload, same disk, same boot, finishes when
the package is absent. Task time for the candidate stays unmeasured, as recorded
in `versions.csv`.

The controls are also too spread to pair with anything: nginx across the five
runs is 5761.70, 8849.57, 9501.30, 10348.02, 12870.65 req/s (median 9501.30,
p99 median 1120 ms, one run at 15.4 ms). A 2.2x spread between identical
control arms is host variance, and subtracting a candidate from it would report
noise. That is a second, independent reason the candidate needs its own clean
run (`20261125-will-w2-norecvmsg-five`, job 1684) rather than a delta against
these controls.

### The variant package is the same set minus one entry, verified byte for byte

`w2-derive.py --drop tcp_recvmsg_locked` rebuilds a package from the original's
own bound descriptors through the same `runtime.link.image.prepare`, so the
claim "only the dropped entry differs" is checkable and was checked:

- `image.tsv`: original 31 functions, derived 30; the only name in
  original-minus-derived is `tcp_recvmsg_locked`; derived-minus-original is empty.
- Every one of the 30 kept objects has the **same sha256** in both packages
  (30 identical, 0 different).

That makes job 1686 a clean A/B on the publication set: if the no-recvmsg arm
finishes where 1683's candidates did not, the difference is that one entry.

### Removing `tcp_recvmsg_locked` removes the WARN but not the stall (job 1686)

Job 1686 publishes the same set minus that one entry (30 entries, 30/30 kept
objects byte-identical - verified by sha256). Its first candidate arm
(`pair-00-upstream`, console `results/kvm-fast-export-20261125/154842-2113179`):

- **No TCP WARN at all** (`grep -c "TCP recvmsg\|WARNING: at bpf_prog"` = 0), so
  that entry was indeed the WARN's cause.
- Publication succeeded: `linked 28`, `functions verified 11 trusted 18
  pipeline_bugs 1`.
- The three clients ran to completion (`redis GET 33277.87/s`, `SET 16981.68/s`,
  `redis.client-rc 0`).
- The guest still never printed `RT_COMPONENT_COMPLETE`; it ends with
  `guest console inactive for 600s`, and the arm is rc 1.

The matching control in the same run
(`pair-00-image`) walks the full phase sequence `before-publication →
publication-return → CASE_REALTIME_END → RT_COMPONENT_COMPLETE`. So the
candidate differs by reaching `before-publication` and never `publication-return`
- i.e. it never records its own withdrawal completing.

Two consequences:

1. `tcp_recvmsg_locked` was the cause of the *WARN*, not of the *stall*. The
   stall is a second, separate defect of this set.
2. Nothing about task time is available from 1686 either until that is fixed; the
   WARN finding stands on its own and does not depend on it.

This is recorded as the next thing to chase for W2, and 1686 is left to finish
its pairs rather than chased batch by batch.

### Reported at two pairs: the stall reproduces, the WARN does not (job 1686)

| arm | WARN count | linked | redis GET | control arms | finished |
|---|---|---|---|---|---|
| pair-00-upstream | 0 | 28 | 33277.87/s | rc 0 | no |
| pair-01-upstream | 0 | 28 | 31690.70/s | rc 0 | no |
| pair-01-image | - | (no package) | - | rc 0 | yes |

Two separate candidate arms, two separate guests, both with the 30-entry set
minus `tcp_recvmsg_locked`: zero WARNs, the same `linked 28`, the clients
completing at 31-33k GET/s, and neither reaching `RT_COMPONENT_COMPLETE`, while
each matching control in the same cohort finishes. The stall is therefore
reproducible and independent of the entry that produced the WARN, and the WARN
finding is reproducible only when that entry is present.

Third candidate arm (`pair-02-upstream`) gives the same result again: WARN
count 0, `linked 28`, no `RT_COMPONENT_COMPLETE`. Three independent guests, the
same split - so the stall and the WARN are two facts about two different
entries, and the stall is what a published arm has to survive.

## The package without `tcp_recvmsg_locked`: five guests, one result (USECASE, 2026-11-25)

A 30-of-31-entry package (the same as the running image minus
`tcp_recvmsg_locked`) was applied in five independent guests. **All five are
the same**: WARN count 0, `functions verified 11 trusted 18 pipeline_bugs 1`
(29 programs loaded - 11 verified, 18 trusted - out of the 30-entry set,
the last being the one `pipeline_bugs 1` entry), and no `RT_COMPONENT_COMPLETE` - each console stops at
`CASE_REALTIME_START` / `COMPONENT_PHASE before-publication`, never returning
from the publication call.

So the two facts separate cleanly and are not the same defect:

- **`tcp_recvmsg_locked` causes the WARN** (`TCP recvmsg seq # bug`, inside
  unmodified `net/ipv4/tcp.c`). Removing it removes the WARN in 5/5 guests.
- **The stall survives its removal**, so the stall is not caused by that
  function. It is the second defect, and it is what a published arm has to
  survive before this candidate is releasable.

## Why the W2 arms stall and the update-stream arms do not: the switched cgroup

Both run the same runner with the same `case4-hold.sh` (byte-identical:
`published` snapshot, wait for `build-controller.rc`, wait for each
`$app.client-rc`, `before-withdraw`), the same build controller and the same
`--scope-from-start`. The one argument that differs is the cgroup the loader is
placed in, and it is the gating one:

| arm | `--cgroup` in `launch.sh` | outcome |
|---|---|---|
| `run-w2-norecvmsg-five.sh`, `run-w2-five-pairs.sh` | `/sys/fs/cgroup/case4-build` | 5/5 guests stall after publication |
| update-stream `run-live-apply.sh` (stage-08 etc.) | `/sys/fs/cgroup/case4-database` | finishes |
| (same scripts, `--switch-application database`) | `case4-database` | finishes |

The build controller (`application_cases.py:1413-1430`) creates
`/sys/fs/cgroup/case4-{app}`, enters it, waits for `/output/clients-go`, and
only then runs `/compile-workload.py`, writing `build-controller.rc` when done.
With `--scope-from-start` the release of `clients-go` is moved into the
publication's own child (`application_cases.py:1481`), and the hold waits for
`build-controller.rc` before it reaches the client waits. So when the loader is
placed in `case4-build`, the process that must release `clients-go` runs in the
same cgroup as the controller that waits for it - and the two wait on each
other. Placing the loader in `case4-database` breaks the cycle: the controller
still waits for `clients-go`, but the loader is released by a process outside
its cgroup.

That explains the whole shape of the result: publication is logged and its
pause measured (it did run), then the guest never reaches `before-withdraw` or
`CASE_REALTIME_END` because the controller's `build-controller.rc` never
appears. It also explains why the same five scripts succeed with
`--switch-application database` on byte-identical `case4-hold.sh` bodies.

### The control arm proves it: same package, cgroup changed, guests finish

`run-w2-norecvmsg-dbslot.sh` (job 1701) is `run-w2-norecvmsg-five.sh` with one
argument changed - `--switch-application database` instead of `build` - so the
loader is placed in `/sys/fs/cgroup/case4-database`. Package, image, pair count,
build workload and data disk are identical.

| arm | loader cgroup | guests finishing | WARN |
|---|---|---|---|
| `w2-norecvmsg-five` (1686) | `case4-build` | **0 of 5 finish** | 0 |
| `w2-norecvmsg-dbslot` (1701) | `case4-database` | **5 of 5 finished** | 0 |

Both publish (`linked 28` in every guest of both arms). The only difference is
the cgroup, and it decides whether the guest reaches `RT_COMPONENT_COMPLETE`.
That is the stall: with the loader inside `case4-build`, its own child's
`clients-go` release and the controller's wait for it are in the same cgroup
and the two wait on each other.

So W2's remaining defect is **an argument in the runner**, not the version:
run the same candidate set with the loader placed outside the build controller's
cgroup and it completes. The measured case-2 task time has to come from that
configuration; the `build`-cgroup runs measure publication but not the task.

### The case-2 task time, measured

All five pairs of 1701 finished with a controller `rc` of 0, so all ten builds
completed. The build task's own window is `build-start.uptime` ->
`build-end.uptime`:

| pair | self-change candidate (s) | image version (s) | delta (s) |
|---|---|---|---|
| 00 | 30.12 | 37.67 | -7.55 |
| 01 | 35.43 | 35.82 | -0.39 |
| 02 | 31.36 | 33.12 | -1.76 |
| 03 | 30.60 | 30.81 | -0.21 |
| 04 | 32.23 | 33.65 | -1.42 |

Medians over the five pairs: **32.23 s candidate, 33.65 s image, median
per-pair delta -1.42 s**, with the deltas running -7.55 s to -0.21 s. (An
earlier version of this table used four pairs and quoted -0.39 s as the
median; -0.39 s is pair 01's own delta, and the two medians of those four
pairs are 35.43/35.82 s. The five-pair figures above supersede it.)

The spread within each version (30.1-35.4 s, image 30.8-37.7 s) is larger than
the median delta, so the honest statement is: **the self-change version's
build task is not slower in any of the five pairs**, and the single number for
`task_delta_seconds` is the five-pair median (-1.42 s) with that range beside
it, not the most favourable pair.

### The services beside it, and data integrity (same five pairs)

The candidate arm's `publication.rc` is 1 in all five because of one named
defect: `__tcp_transmit_skb` fails to load (`-ENOENT`) on the ldimm64 of
`__wk_literal_2F776F...tcp_output.c.synack_ecn_bytes`, a literal named from
the transient staging path (the same defect as item 19's 1-of-31). The receipt
therefore reports `returncode 1` while `linked_entries 28 == restored_entries
28` and `loaded_programs {verified 11, trusted 18}` - the other 28 entries
published and were withdrawn. The runner raised on that status, so these arms
were never summarised; the raw directories hold every metric and are read here
with the same `parse(raw, ('nginx','redis','database'), 'postgres')` the runner
uses.

| quantity (median of 5 pairs) | image version | self-change candidate | median difference |
|---|---|---|---|
| nginx requests/s | 12225.35 | 12634.27 | +384.54 |
| nginx p99 | 648.02 ms | 374.22 ms | -31.02 ms |
| redis GET/s | 32719.30 | 32464.37 | +496.27 |
| redis GET p99 | 2.927 ms | 2.847 ms | +0.016 ms |
| redis SET/s | 15363.34 | 15917.48 | +554.14 |
| redis SET p99 | 17.599 ms | 17.951 ms | +0.128 ms |
| pgbench txn/s | 631.868 | 638.753 | +19.765 |
| pgbench p99 | 105.552 ms | 133.591 ms | +24.616 ms |

Two readings are honest and no more:

- **All ten arms measured a full window**: the client window
  (`phase-clients-started` -> `phase-clients-finished`) is 90.4-100.0 s in
  every arm, and `nginx.client-rc`, `redis.client-rc` and `database.client-rc`
  are all 0, so no rate above is a truncated window.
- **Every arm's data was intact**: `database-integrity.rc` is 0 in all ten
  arms (pg_amcheck clean), each app's `worker-rc` is 0 in all ten, and no
  nginx/redis client error counter is nonzero. The self-change build therefore
  produced complete data while running beside the services.
- **The service-level differences do not separate from run-to-run noise.**
  Per-pair ratios swing both ways with big amplitude (nginx p99 0.30x to 2.08x,
  pgbench p99 0.98x to 2.07x), and the median of five pairs on a shared host
  does not establish a direction for any of them. They are reported because
  case 2 asks for the services' tail latency beside the task, and they say
  "the services kept serving with the same order of magnitude", not "the
  candidate is faster or slower".

This closes the "case 2 has no measured task time" gap: `task_delta_seconds`
now has five paired measurements behind it, with the services' tails and the
data-integrity result beside them.

### What the five pairs do and do not decide

The keep rule written before the allocator cohort says a version is kept only
when a second identical cohort puts its median on the same side. Job 1701 is
**one** cohort, so the correct status of the W2 set is measured-once, not
kept: five of five pairs faster on the build task, median -1.42 s, and no
second cohort, because the operator's one-run rule (2026-11-25 10:10) allows
a repeat only on his agreement or a named bug, and "the numbers are noisy" is
not a bug. `case-summary.json` records `first_kept_gain_seconds` as still
null with that reason.

2026-11-26 filename lookup: original Linux tools/lib/api entry1834 actually
hit make PID7858 before candidate source06c8bedfd0. Producer1835 compiled
success-first control flow, then1836 normal control rejected-13; verbose
capture is incomplete-28/truncated, terminal cause unknown. Item19 rejected
control/2pending. No candidate publication, timing, p99/integrity comparison
or trusted fallback. Original final services/restoration remain pending.
See next7-filename/analysis.md. First kept gain remains null.

1834 original filename diagnostic is now complete0: actual make7858 entry,
all16 task/ELF/clientworker/5namedbytes/pg/publication rc0, verified1/trusted0,
pubrestore1/1/errors0. Nginx32 request timeouts are retained; debug p99
nginx203.31/RedisSET62.399GET45.055/PG7208.23ms, debug build10.346144367s,
no gain or paired-control claim. Candidate1836 remains refused/unexecuted.
See next7-filename/original-witness-1834/result.json.

up_write post-decrement proposal: original1841 actual make7791 entry was
committed before source2d9ef12540. Producer1842 compiled different BPF code
(C-baseline1216B/candidate1224B; not a JIT/running-baseline size comparison).
1843 original ordinary verified0; candidate rejected-13 at59, R3 bitwise
operator |= on pointer prohibited; item19 rejected/91pending. No candidate
publication, entry, timing, p99/integrity comparison or trusted fallback.
Original1841 final services/restoration pending. See next8-rwsem/analysis.md.
First kept gain remains null; planned candidate witness/cohort withdrawn.

1841 up_write original full diagnostic is complete0: make7791 entry, all16
controller/build/ELF/clientworker/5namedbytes/pg/publication rc0, verified1,
publication/restoration1/1 and errors0; nginx errors0. Debug observations
stay in next8-rwsem/original-witness-1841/result.json/results.csv, without
paired control/gain claims. Candidate1843 stays refused/unexecuted; first
kept gain null. No unfinished1841 or repeated witness.

current_time queried-XOR proposal: original1847 actual make9252 JIT entry
was committed18ecccfd84 before C source9c7ca6591e. Producer1848 compiled
one bound target, C-baseline BPF176B/candidate168B (not JIT/time gain).
1850 original and candidate both ordinary verified0; candidate item19 OPEN8
with0failures retained, not full proof. Actual candidate entry shell1851
complete0/scope and single publisher reviewed; one candidate build hardware
diagnostic1852 submitted, no publication/entry or service/integrity result
claimed yet. Original1847 final services/restoration pending. No task-time
cohort submitted; first kept gain null. Plan: next9-time-plan.json.

1847 original current_time diagnostic is complete0: make9252 actual entry,
all16 task/ELF/clientworker/5namedbytes/pg/publication rc0, verified1/trusted0,
pubrestore1/1/errors0/nginxerrors0. Prewarm RCU stall at kernel_init_pages in
busybox is retained, without candidate attribution or exclusion/repeat.
Debug p99 nginx310.59/RedisSET57.183GET58.847/PG1842.057ms and build5.246021959s
are not controls or gains. Candidate1852 is now published verified1 with
actual make9724 JIT entry; final candidate services/integrity/restoration
pending. Both timed host preparations1853/1854 complete0, same scope/no
observer/control0candidate1outer and inner0; no timing submitted or gain.
Full results and entry evidence are in next9-time.
