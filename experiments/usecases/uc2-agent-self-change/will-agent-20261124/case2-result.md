# Case study 2: deciding-number record (RQ7, RQ5)

## Result and counting unit

**No first kept gain has been observed after 36 build-loop proposal records
and 30 actual timed-cohort submissions. Kept = 0; time to first kept gain =
null, not zero.** Of those submissions, 28 have ended (including stopped,
invalid and incomplete attempts) and two,1875/1921, remain in progress.
The observation starts with producer1452 at2026-11-24T20:16:05.177032180Z;
there is no first-kept endpoint. The latest returned timing-window increment is2026-11-27T00:36:02Z;
ended cohorts retain their frozen per-job windows. Partial host streams are
marked separately from completed arms.

For **all proposals across both lanes**, add VERIFY's one nginx-only
`tcp-poll-established-likely` extension: **37 proposal records total,
still zero kept**. Its separate trusted/unverified service timing cohort1903
has five completed arms and two complete pairs:the first nginx p99 ratio1.3482142857142858
and16 candidate timeouts already violate its predeclared keep conditions.
The requested build-loop deciding number remains **N=36,M=30**;across both
lanes and primary metrics the inclusive record is **N=37,M=31** (30 build
submissions plus1 service submission). These are submission records,not31
valid complete cohorts. The service p99 rule does not become a build-time
gain. Neither count is a coverage number from the frozen six-number framework.

The inventory is the31 records in [versions.csv](versions.csv) plus the five
allocator records in [pending-versions.json](pending-versions.json).
Old pending/publication labels in those historical ledgers are superseded by
this reconciled record. Intake/binding revisions r1/r2/r3 remain separate
proposal records; they are not36 different functions or algorithms.
Scheduler/wake placement is one `select_task_rq_fair` proposal; folio/lruvec
is one `lruvec_stat_mod_folio` proposal, not two each. W2 sets count once per
proposed set, not once per member. The extra service row comes from its
[VERIFY plan](verify-service-tcp-poll-20261126/plan.json).

| Disjoint disposition of build-loop proposal records | Number |
|---|---:|
| Refused by ordinary verifier (site report retains refusal) | 16 |
| Ordinary verified, refused by site checker | 3 |
| Dependency/load infrastructure failure before instruction verification | 1 |
| Compiled but generated code identical; discarded without candidate timing | 3 |
| Published/runtime attempts closed without a kept gain | 11 |
| Admitted, actual candidate entry witnessed, timed cohort still open | 2 |
| **Total** | **36** |
| **Kept** (subset of total) | **0** |
| **Not entered**, established by a bounded negative hardware-entry witness | **0** |

The ten closed attempts do not mean ten candidates with proven build entry.
Publication/table loading, complete task times, and actual entry are separate
columns below. Missing entry evidence stays unknown. Refusal/not published,
wrong cgroup and an incomplete witness are not negative entry witnesses.
In particular,1768 observed seven actual direct entries while615 observations
of the registered program still read run_cnt0. All earlier run_cnt-based
absence claims, including the06:42 A/B stop rationale, are superseded.

## Setup, comparison and decision rules

Frozen kernel c6426300d83284b1a41d6fc039ca20944912e017, the existing Native
image/base and existing component producer were used. Guests have4vCPU,
2GiB with nginx,Redis and PostgreSQL beside the build. The libbpf arm is
`tools/lib/bpf`/`libbpf.so`; the `linux` arm actually builds Linux
`tools/lib/api/libapi.a` with `make -j4`. It is **not a kernel image or kernel
subtree build**. No kernel-source payload, image, benchmark configuration,
Native build or published paper number was changed to improve this result.
The retained profiles are Linux1448 and libbpf1449; the item6 stop-all-vCPU
sampler is evidence of reach/context, not an effect-size estimator.
Its spin-lock share is biased (13c03d9411); no gain is predicted from it.

In all timing tables, C=image/control and V=proposed version; delta is
**V minus C in seconds**, paired by cycle, then median across complete pairs.
Faster means strictly delta<0. Partial, scope-invalid or defective pairs are
marked descriptive and cannot supply a keep verdict. In particular30 is the
number of build timed submissions, **not30 complete valid experiments**.
Producer, host preparation, profile and untimed entry-witness jobs are excluded.
1650 has no selected execution receipt and is excluded; only the actually run
1654 trial is counted.1518 was a controller diagnostic, not a timed pair cohort.
Every counted job's selected trial, raw path and source window are in
[case2-cohort-summary.json](case2-cohort-summary.json).

The early stat confirmation rule was stated before1624: a comparable median
must retain1623's faster sign, otherwise withdraw
([original plan](confirmation-1624-plan.json)). It reversed sign. Early atime
and allocator cohorts had slower medians; clockevents produced no complete
pair. They are not retroactively evaluated with a later rule.
For fourth and later cohorts the stated rule is **all five pairs faster AND
median(V-C)<=-0.005*median(C)**, with required build/ELF/client+worker,
named-byte snapshots, final pg_amcheck and publication/restoration checks
successful. An incomplete cohort cannot pass. No pair is excluded or repeated
for host load; only the recorded authorized/named-defect reruns are included.
Entry witnesses are untimed and separate from timing guests. Finite prefix
hits include controller/setup activity and stop at the first make witness;
they do not measure full-build frequency, branch reach, speedup or isolation.

New proposal1900 is a distinct counter source version after the discarded
signfold idiom. Its two-sided predicate preserves retained S64_MIN and every
s32 batch sign;CAS/IRQ-lock/re-read behavior and batch are unchanged.
The existing producer emits560B C-original vs480B candidate before/after
binding. Smaller BPF is neither a task gain nor a safety verdict. Its own
C-original IR retains llvm.abs.i64(...,false);source/IR/disassembly evidence
is in [producer1900](next12-counter-two-sided/candidate-producer-1900/result.json).
Host-only preparation1905 also completed0:single outer publisher,no inner
publisher,the same build child,and observer close before waiting for clients.
Paired [ordinary/item19 report1902](next12-counter-two-sided/sites-1902/result.json)
completed0:both ordinary programs verified,candidateOPEN38/0failures. The38
unresolved premises are5site,3write-set and30coverage records,not a full proof.
Actual host preparation1905 is0;the unique candidate entry/full diagnostic1908
has [hardware entry evidence](next12-counter-two-sided/candidate-witness-1908/entry-result.json):
make PID/TGID22302 hit the armed candidate JIT entry. Its [full diagnostic](next12-counter-two-sided/candidate-witness-1908/result.json)
returned0;the finite prefix is not frequency or performance evidence. M is now30 after actual submission1921. No running cohort/package is changed.

## Every proposal

All37 rows below are proposed; blank timing means unmeasured, not zero.
`OPEN<n>` is a report with unresolved premises, not a proof of equivalence.
Refusals are compiler/verifier/site observations, not semantic counterexamples.
The machine-readable inventory is [case2-proposals.csv](case2-proposals.csv).
The first13 rows retain all initial three intake rounds, followed by allocator
and W2 sets, fourth readahead, fifth and sixth proposals, then the service extension.

| # / group | Proposed version and target | Producer / item19 jobs; admission or refusal category | Publication / workload entry | Task-time outcome; kept? |
|---|---|---|---|---|
| 1 / early | `kernel-init-unroll4` / `kernel_init_pages` | 1452 / 1457; normal/site -22: unsupported helper bpf_unspec#0 | No candidate publication or entry observation. | No task comparison; refused. |
| 2 / early | `filemap-retry-reset` / `filemap_get_entry` | 1462 / 1465; normal verified; site new_relaxation_site x2 (33 pending) | No candidate publication. | No task comparison; refused. |
| 3 / early | `atime-filter-order` / `atime_needs_update` | 1481 / 1489; -13: R9 untrusted_ptr_or_null_ | No candidate publication. | No task comparison; refused. |
| 4 / early | `stat-output-merge` / `vfs_getattr_nosec` | 1482 / 1489; -13: R1 untrusted_ptr_or_null_; site also new relaxation (77 pending) | No candidate publication. | No task comparison; refused. |
| 5 / early | `clockevents-compact-fallback` / `clockevents_program_event` | 1484 / 1489; -13: R6 trusted_ptr_or_null_ | No candidate publication. | No task comparison; refused. |
| 6 / early | `atime-filter-order-r2` / `atime_needs_update` | 1499 / 1503; same nullable/untrusted pointer refusal (37 pending) | No candidate publication. | No task comparison; refused. |
| 7 / early | `stat-output-merge-r2` / `vfs_getattr_nosec` | 1500 / 1503; same pointer refusal plus site new relaxation (77 pending) | No candidate publication. | No task comparison; refused. |
| 8 / early | `clockevents-compact-fallback-r2` / `clockevents_program_event` | 1501 / 1503; same pointer refusal (38 pending) | No candidate publication. | No task comparison; refused. |
| 9 / early | `filemap-retry-reset-r2` / `filemap_get_entry` | 1502 / 1503; normal verified; site source_protocol_order (39 pending) | No candidate publication. | No task comparison; refused. |
| 10 / early | `atime-filter-order-r3` / `atime_needs_update` | 1506 / 1510; normal verified; site OPEN47 | Published verified; hardware1603:216 prefix hits, including make. | 1516/1578 incomplete;1612 slower;1614 2/5 faster, median +0.074936191s; withdrew. |
| 11 / early | `stat-output-merge-r3` / `vfs_getattr_nosec` | 1507 / 1510; normal verified; site OPEN86 | Published verified; no separate candidate hardware-entry witness retained. | 1527 slower;1623 3/5,-0.310881336s;1624 2/5,+0.303292494s; confirmation sign reverses, withdrew. |
| 12 / early | `clockevents-compact-fallback-r3` / `clockevents_program_event` | 1508 / 1510; normal verified; site OPEN46 | Published verified; no hardware-entry witness;1533 both arms incomplete. | No complete pair; no task-time verdict, not kept. |
| 13 / early | `filemap-retry-reset-r3` / `filemap_get_entry` | 1509 / 1510; normal verified; site source_protocol_order (39 pending) | No candidate publication. | No task comparison; refused. |
| 14 / allocator | `slab-free-fastpath-order` / `slab_free` | 1631 / 1635,1648; original/candidate -13 pointer provenance, R5/R1 invalid memory | No candidate publication. | No task comparison; refused. |
| 15 / allocator | `free-to-pcs-cached-capacity` / `free_to_pcs` | 1632 / 1635,1648; candidate verified; original -22; site OPEN/write-set premises | Table-only load/publication; no binding or separate workload-entry witness. | 1638 stopped;1647 complete builds:2/5,+0.464696765s; no gain, not kept. Loaded body is not entry evidence. |
| 16 / allocator | `alloc-from-pcs-node-first` / `alloc_from_pcs` | 1633 / 1635; candidate verified; original -22; site OPEN | Executable code identical; not published/timed. | Discarded identical generated code; not a refusal or a speed result. |
| 17 / allocator | `kmem-cache-free-single-load` / `kmem_cache_free` | 1641 / none; ordinary/site not run or reported | Executable code identical; not published/timed. | Discarded identical generated code; not a refusal. |
| 18 / allocator | `handle-mm-fault-single-vmflags` / `handle_mm_fault` | 1642 / 1643; both -22 invalid func unknown#3216/#3480 | No candidate publication. | No task comparison; refused. |
| 19 / W2 | `w2-request-lease` / `31-entry W2 set` | existing bound units / 1653; 11 verified,19 rejected,1 missing-literal load failure; mixed trusted publication | 1654 missing lease adapter;1683 trusted tcp_recvmsg_locked emitted TCP seq WARN twice. | 1654/1683 no complete comparison; lease unavailable and trusted receive path unsafe; not kept. |
| 20 / W2 | `w2-no-recvmsg` / `30-entry W2 set` | existing bound units / 1653 inherited,1701 load; 11 verified,18 trusted,1 __tcp_transmit_skb staging-literal ENOENT | 1686 incomplete;1701 loader in case4-database, build in sibling case4-build;publication rc1. | 1701 raw builds4/5 faster, median -1.474156251s (historical uptime table5/5,-1.42s); scope invalid, no scoped gain. |
| 21 / fourth | `ra-async-grow-double` / `page_cache_async_ra` | 1734 / 1735; candidate verified/site OPEN; original -22 inode offset -656 | Repaired hardware1787 positive:1 prefix entry,make1. | 1792 2/5,+2.066878986s; withdrew. Earlier scope/duplicate-publication defects below. |
| 22 / fourth | `ra-sync-grow-double` / `page_cache_sync_ra` | 1736 / 1738; candidate verified/site OPEN; original -22 inode offset -656 | Repaired hardware1788 positive:3 prefix entries,make1. | 1793 1/4,+5.473725229s;pair04 both QMP startup failures, incomplete full rule; not kept. |
| 23 / fifth | `select-task-rq-fair-sync-stay` / `select_task_rq_fair (scheduler/wake placement)` | producer job not retained / 1744; original -13 PC51 cpumask.bits; candidate -13 PC48 cpus_ptr+792 | Original sampler reach only; candidate refused, never published. | No task comparison; refused. Wake placement is this proposal, not an extra proposal. |
| 24 / fifth | `slab-fresh-first` / `___slab_alloc` | 1745 / 1746; both -13: R1 scalar/R8 untrusted pointer;231/354 pending; no frozen text binding | Candidate never published. | No task comparison; refused. |
| 25 / fifth | `dlookup-hash-first` / `__d_lookup_rcu` | 1747 / 1748; original -22 referenced/trusted R1 required; candidate -13 untrusted R1 | Candidate never published. | No task comparison; refused. |
| 26 / fifth | `qspin-pending-queue-early` / `queued_spin_lock_slowpath` | 1749 / 1750; both -22 pointer offset -34359738368,PC58/52 | Original sampler reach; candidate never published. Stop-all-vCPU sampling biases spin share. | No task comparison; refused; no expected effect inferred from sample share. |
| 27 / fifth | `idmap-one-extent` / `map_id_range_up` | 1751 / 1752; -2 missing cmp_map_id;0 instructions processed | No candidate publication/entry. | Dependency/load failure, not an instruction-level verifier refutation; no task comparison. |
| 28 / fifth | `avg-vruntime-nice0-divide` / `avg_vruntime` | 1755 / 1756; verified; site OPEN20,0 failures | Hardware1768:7 actual entries (make/cc1/gcc/sh), despite615 observations with run_cnt0. | 1759 mixed runner;1771 corrected3 complete pairs,0/3 faster,+38.334485137s; failed arms retained, not kept. |
| 29 / fifth | `idmap-inline-search` / `map_id_range_up` | 1762 / 1763; original/candidate verified; site OPEN32,0 failures | Hardware1786:1194 prefix hits,make1. | 1766 invalid-counter stop;1773 post-build silent progress;1794 4/5,-1.708308873s, pair03 +7.472688362s; fails all5, withdrew. |
| 30 / sixth | `lruvec-inline-state-wrapper` / `lruvec_stat_mod_folio (folio/lruvec)` | 1827 / 1828; -22 PC74 offset_bounds: -2147483648 on trusted_ptr_;139 pending | Original1824 actual make15981 before new C; candidate never published. | No candidate timing; refused. Folio and lruvec name the same proposal. |
| 31 / sixth | `filename-success-first` / `filename_lookup` | 1835 / 1836; ordinary control -13; verbose -28 truncated23,304,974B,terminal cause unknown;site rejected/2 pending | Original1834 actual make7858; candidate never published. | No candidate timing; refusal category not resolved beyond retained control. Original32 nginx timeouts retained. |
| 32 / sixth | `rwsem-postdecrement-waiters` / `up_write` | 1842 / 1843; -13 PC59 R3 bitwise &#124;= on pointer;91 pending | Original1841 actual make7791; candidate never published. | No candidate timing; refused. |
| 33 / sixth | `time-queried-xor` / `current_time` | 1848 / 1850; original/candidate verified; site OPEN8,0 failures | Candidate1852 actual make9724,full diagnostic rc0. | 1860 complete0:10arms/5pairs,3/5 faster,median -0.652358035s;pair01+27.935148469s/pair04+1.069599533s fail all5 rule;withdrawn/not kept,all5 restores1/1. |
| 34 / sixth | `idmap-single-id-count1` / `map_id_range_up` | 1863 / 1864; original/candidate verified; site OPEN32,0 failures | Candidate1867 actual make10898,full diagnostic rc0. | 1875 running:7arms/3pairs,2/3 faster,median-36.501242613s;pair03 candidate123.043520751s/10timeouts unpaired,host31.96;no full5-pair verdict. |
| 35 / sixth | `counter-signfold-abs` / `percpu_counter_add_batch` | 1896 / 1897; original/candidate verified; site OPEN36,0 failures | Original1888 actual make22063 (4710 prefix); candidate generated bytes identical560B. | Discarded; no candidate publication/witness/timing. Original1888 full instrumented diagnostic0 (19:16 UTC),not a candidate gain. |
| 36 / sixth follow-up | `counter-two-sided-threshold` / `percpu_counter_add_batch` | 1900 / 1902;C-original560B,candidate480B;ordinary verified/siteOPEN38,0failures | Original1888 actual make22063/full0 before new C;host preparation1905single publisher/scope/observer lifecycle0;1908 hardware make22302/full diagnostic0;verified1/trusted0,pub/restore1/1/errors0. | 1921 running:3arms/1pair,first delta-23.682980207s;pair01 candidate136.163368217s/20timeouts unpaired,host31.96;no full5-pair verdict. |
| 37 / service extension | `tcp-poll-established-likely` / `tcp_poll (nginx, VERIFY)` | 1889 / 1891; ordinary/site both -13 nullable rcu_untrusted_socket_wq (PC137/132);120 pending | Original1882 and trusted1895 actual nginx152 entry;1895 full0,trusted1,pub/restore1/1;47 instrumented nginx timeouts retained. | Service-primary p99 cohort1903:5/10 arms,2/5 pairs;first ratio1.3482142857142858/timeouts0→16;second p991420→438.72ms,ratio0.30895774647887325/timeouts62→32;observed keep conditions failed,no gain;full cohort pending,trusted/unverified. Separate from30 build cohorts. |

## All timed-cohort submissions, with host load

The following table contains30 build-loop submissions. The additional
service-primary cohort1903 is tabulated separately below,with its own p99
metric and keep rule;it is not inserted into task-time medians.

Load cells are **range of per-arm maximum host1-minute load**, C / V,
from marker windows where available; they are not means or CPU utilization.
A dagger means some observations are from an incomplete arm's available host
stream, so its window differs or is partial. A dash means no observation.
Stopped1773's host samples are bounded by that selected trial's start/end;
its frozen [windows-at-stop.csv](next5-idmap-inline/cohort-1773/windows-at-stop.csv)
has zero complete pairs. Later files in the current raw directory are retained
but cannot replace the stopped-trial evidence. Frozen per-job windows take
precedence over later mutable raw aggregates. Host load112.90 is retained,
including in1794's saved control window; no high-load exclusion is applied.

| Job | Proposal / workload | Complete task pairs; faster / complete | Median V-C (s) | Host load C / V | Decision / defect |
|---|---|---|---:|---|---|
| 1516 | atime / libbpf | 0; 0/0 | — | 20.00 / 20.42 † | Both arms incomplete; controller progress defect, no verdict. |
| 1527 | stat / libbpf | 1; 0/1 | +1.117921541 | 5.27 / 10.39 | Single complete pair slower; later five-pair cohorts decide. |
| 1533 | clockevents / libbpf | 0; 0/0 | — | 23.96 / 31.03 † | Both guests incomplete; local build times are not complete arm results. |
| 1578 | atime / libbpf | 0; 0/0 | — | 28.38 / 16.49 † | Controller/task local output but incomplete clients; no complete pair. |
| 1612 | atime / libbpf | 1; 0/1 | +2.975450026 | 7.10 / 6.65 | Single complete pair slower. |
| 1614 | atime / libbpf | 5; 2/5 | +0.074936191 | 4.50–5.60 / 4.42–7.57 | Five pairs;slower median,withdraw. |
| 1623 | stat / libbpf | 5; 3/5 | -0.310881336 | 3.89–8.41 / 4.95–6.74 | Negative median;predeclared confirmation1624 required. |
| 1624 | stat / libbpf | 5; 2/5 | +0.303292494 | 5.03–7.11 / 4.54–6.52 | Confirmation sign reversed;withdraw. |
| 1638 | free_to_pcs / libbpf | 0; 0/0 | — | 9.76 / 10.25 † | Stopped under obsolete nonzero publication-counter criterion;no complete pair. |
| 1647 | free_to_pcs / libbpf | 5; 2/5 | +0.464696765 | 7.31–16.83 / 8.76–15.35 | Ten guest builds/checks complete;host summary table-only accounting rc1 retained;slower median,not kept;no direct-entry proof. |
| 1654 | W2 lease / libbpf | 0; 0/0 | — | 4.56–11.79 / 5.46–11.44 † | Missing task-lease/migration adapter on frozen image;candidate incomplete. |
| 1683 | W2 unleased / libbpf | 0; 0/0 | — | 5.12–9.60 / 6.54–13.43 † | Trusted tcp_recvmsg_locked sequence-accounting WARNs;candidate incomplete;not kept. |
| 1686 | W2 no recvmsg / libbpf | 0; 0/0 | — | 4.19–13.98 / 5.18–16.24 † | Build-controller/publication path stalls;candidate incomplete. |
| 1701 | W2 no recvmsg / libbpf | 5; 4/5 | -1.474156251 | 5.92–7.65 / 4.76–6.93 | WRONG SCOPE:loader case4-database,build case4-build;publication rc1;descriptive only. |
| 1737 | async RA / libbpf | 5; 3/5 | -1.732868559 | 3.70–6.11 / 4.49–5.58 | WRONG SCOPE:case4-database vs case4-build;no scoped task verdict. |
| 1739 | sync RA / libbpf | 5; 2/5 | +1.266262536 | 4.05–9.19 / 4.15–11.72 | WRONG SCOPE;no scoped task verdict. |
| 1740 | async RA / Linux tools | 4; 1/4 | +0.127220583 | 5.49–9.19 / 6.29–11.72 † | WRONG SCOPE;one pair incomplete;no scoped task verdict. |
| 1741 | async RA / Linux tools | 3; 3/3 | -0.489534038 | 4.25–20.07 / 4.49–11.57 † | Scope corrected but runner placement/incomplete-arm confound;reach unknown in these arms. |
| 1742 | async RA / libbpf | 2; 1/2 | +0.767814949 | 11.33–18.41 / 11.82–20.07 † | Stopped duplicate-startup-publication defect;reach unknown;run_cnt-based not-reached rationale withdrawn. |
| 1743 | sync RA / libbpf | 0; 0/0 | — | 17.43–18.41 / 12.04–14.06 † | Stopped duplicate-startup-publication defect;no complete pair,reach unknown. |
| 1759 | avg_vruntime / libbpf | 4; 2/4 | -0.415905617 | 6.47–14.06 / 5.57–17.43 † | Mixed runner/double publication;descriptive only,no attribution. |
| 1766 | inline ID-map / libbpf | 1; 0/1 | +2.313944138 | 4.32 / 9.68–10.08 | Clean first pair retained;stopped by invalid run_cnt0 absence criterion (named process defect). |
| 1771 | avg_vruntime / libbpf | 3; 0/3 | +38.334485137 | 4.98–22.25 / 5.05–22.56 † | Corrected single publication;7 arms succeed,3 fail;0/3 complete pairs faster,no keep. |
| 1773 | inline ID-map / libbpf | 0; 0/0 | — | 22.40 / 9.58–22.20 † | post-build-client-wait-silent-progress;stopped rc1,no complete pair at stop. |
| 1792 | async RA / libbpf | 5; 2/5 | +2.066878986 | 17.37–23.16 / 16.05–112.90 | Repaired scope/publication/client progress;full5pairs,2faster,withdraw. |
| 1793 | sync RA / libbpf | 4; 1/4 | +5.473725229 | 17.37–23.16 / 16.05–112.90 | Four pairs;pair04 both QMP handshake failures before application startup;incomplete,not kept. |
| 1794 | inline ID-map / libbpf | 5; 4/5 | -1.708308873 | 11.60–112.90 / 13.22–23.16 | Full5pairs,4faster;pair03 +7.472688362s fails all5 rule,withdraw. |
| 1860 | current_time / Linux tools | 5; 3/5 | -0.652358035 | 13.98–33.13 / 22.23–32.11 | COMPLETE0;pair01+27.935148469s and pair04+1.069599533s fail all5 faster;median threshold passes;withdraw/not kept,all5 restores1/1. |
| 1875 | single-ID map / libbpf | 3; 2/3 | -36.501242613 | 30.25–33.13 / 29.68–32.74 | RUNNING:7arms/3pairs;new pair03 candidate123.043520751s/10timeouts unpaired,host31.96;no full5-pair verdict. |
| 1921 | two-sided counter / libbpf | 1; 1/1 | -23.682980207 | 30.25 / 29.68–31.96 | RUNNING:3arms/1pair;new pair01 candidate136.163368217s/20timeouts unpaired,host31.96;no full5-pair verdict. |

1701 requires a window correction: the earlier report's controller-uptime table
recorded5/5 faster,median-1.42s. Re-reading its stored **build-metrics wall_ns**
produces4/5 faster,median-1.474156251s. These are different timing windows;
the table above consistently uses the build's wall_ns. Neither is a scoped
build effect because the loader and build were siblings, and all candidate
publication.rc values were1. The rejected literal dependency and trusted
entries are retained. This replaces the old claim that only a second cohort
stood between1701 and a kept gain.

Service extension1903 and the30 build submissions make31 inclusive timed submissions. The evidence
is VERIFY's already committed [first-control result](verify-service-tcp-poll-20261126/cohort-1903/pair-00-image/result.json)
(9cf3aae894),[candidate result](verify-service-tcp-poll-20261126/cohort-1903/pair-00-upstream/result.json)
and [first-pair comparison](verify-service-tcp-poll-20261126/cohort-1903/pair-00-comparison.json)
(60f15448dd). The [five-arm window snapshot](verify-service-tcp-poll-20261126/cohort-1903/windows-through-pair-02-image.csv)
retains the original runner's records.
Its paths and jobs remain owned by VERIFY;this aggregate record only reads
their committed evidence. The separate [service arm CSV](case2-service-cohort-arms.csv)
contains both completed pairs and the next unpaired control;the build arm
CSV has220 rows in this snapshot. The [third-arm result](verify-service-tcp-poll-20261126/cohort-1903/pair-01-upstream/result.json)
(0248dd75b3) records438.72ms nginx p99 and32 timeouts,with publication/
restoration1/1 and integrity returncodes0. Its [cycle1 control](verify-service-tcp-poll-20261126/cohort-1903/pair-01-image/result.json)
and [second-pair comparison](verify-service-tcp-poll-20261126/cohort-1903/pair-01-comparison.json)
(aa84446cb4) record control1420ms/62timeouts and ratio0.30895774647887325.
The zero-request-errors condition still fails. The [third control](verify-service-tcp-poll-20261126/cohort-1903/pair-02-image/result.json)
(66b1cab6e4) records1380ms p99/36timeouts,host31.96 and integrity returncodes0;
its candidate is unfinished,so no third pair ratio is available. Combined returned arm records are225,
with different primary metrics kept explicit.

| Job | Primary metric | Completed arms/pairs | Control result | Host load1 max C/V | Decision |
|---|---|---|---|---|---|
| 1903 | nginx p99,lower is better | 5/10 arms;2/5 pairs | first ratio1.3482142857142858/timeouts0→16;second p991420→438.72ms/ratio0.30895774647887325/timeouts62→32 | first31.03/32.11;second29.68/30.25 | RUNNING;observed ratio/error conditions failed,no kept gain;full five-pair median pending;candidate trusted/unverified |

The [service plan](verify-service-tcp-poll-20261126/plan.json) requires all5
candidate/control nginx p99 ratios below1 and their median at most0.995,
plus its stated completion,integrity,zero nginx errors and publication/restore
conditions. It allows one cohort;host load does not exclude or repeat an arm.
This differs from the build task-time rule and is not pooled with it.
Control Redis SET/GET p99 is107.839/121.983ms,PostgreSQL3360.893ms.
Its background build115.589126724s,ELF/validation,controller,clients/workers,
five named-byte phases and final pg checks all return0. There is no candidate
publication in the control;host vCPU runqueue wait9719193.158135ms is retained.

The first candidate timing arm returns0,with trusted1/verified0 and
publication/restoration1/1/errors0. All six client/worker statuses,five
named-byte phases,build/ELF/validation/controller and pg checks are0.
Its nginx1471.92req/s,p991510ms and16 timeouts remain distinct from those
exit statuses. Redis SET/GET p99 is142.975/105.023ms,PostgreSQL4361.368ms;
background build154.513719693s,vCPU wait10297251.472538ms. The first
pair cannot satisfy either every-ratio-below1 or zero-nginx-errors condition;
no full five-pair median or causal effect is inferred. The one original
cohort continues with all arms retained and no noise repeat.

Candidate [diagnostic1895](verify-service-tcp-poll-20261126/candidate-entry-1895/final/result.json)
was an untimed instrumented run:full0,verified0/trusted1,publication/restoration
1/1/errors0,with actual nginx entry. It still had47 nginx timeouts;diagnostic
p99ms were nginx543.44,Redis SET168.703/GET111.551,PostgreSQL2606.232.
Those errors are not erased by rc0 and those debugger timings are not a
matched pair or a gain. Ordinary/site refusals remain safety limitations.

A/B entry is positive, not absent: repaired hardware1787/1788 recorded1/3
prefix entries (make1 each) while a libbpf build ran. Failed witnesses
1779/1780/1781 and1742's post-build stall were one shared
`post-build-client-wait-silent-progress` path defect, not candidate results.
Duplicate startup publication was repaired by c6729a4fa5; repaired witness
shutdown/progress then supported1792/1793 and the authorized1794 rerun of1773.
The earlier A/B stop remains recorded as a defective publication/stopped
attempt, with reach unknown for those specific arms. No A/B run is called
not-entered from a zero registered counter or missing RIP sample.

The strongest negative-median full corrected cohort is1794:4/5 faster,
median-1.708308873s (-2.6096% of median control), but pair03 is slower by
7.472688362s. It therefore fails the stated all-five requirement, despite
passing the median magnitude condition. Async1792's median is slower by
2.066878986s (+3.141%); sync1793 has only four pairs and a slower descriptive
median. None supplies a first kept gain or a reason to tune the rule.

## Service tails, integrity and incomplete output

[case2-cohort-arms.csv](case2-cohort-arms.csv) records each returned arm's
task time, service p99 in milliseconds (nginx,Redis SET/GET,PostgreSQL),
nginx timeouts, named integrity fields where the stored window has them,
loader fields and the exact source path. Empty fields mean unavailable;
a failed or missing export is not a clean integrity result. Reports with the
complete per-arm raw return codes and publication receipts include
[async1792](next4-postdefect-timing-result/1792/analysis.md),
[sync1793](next4-postdefect-timing-result/1793/analysis.md),
[ID-map1794](next5-idmap-inline/cohort-1794/analysis.md),
[avg_vruntime](next5-avg-vruntime/analysis.md), and the original early
[1614](measurement-1614/result.json),[1623](measurement-1623/result.json),
[1624](measurement-1624/result.json) records. Refused/unpublished candidates
have **no candidate task delta,p99 or integrity measurement**; original
witness diagnostics cannot fill those cells.

The ten successful arms in1792 and1794, and the eight successful arms in1793,
record build/ELF/client+worker/named-byte/final pg_amcheck return codes0.
Candidate publication/restoration is1/1 with errors0 and verified1/trusted0.
This does not erase nginx request timeouts:1792 C56/V24,1793 C8/V15,1794
C8/V43. ID-map1794 candidate pair02 PostgreSQL p99 is14224.991ms.
The early stat cohorts' negative then positive medians do not establish
stable service or task improvement; table-only1647 does not establish
execution of its selected function. W2 trusted sequence WARNs and pipeline
failures are adverse results, not verified-safe service evidence.

1860 now has six successful returned arms. Pair00 is8.159192724 ->
7.506834689s; pair01 is17.495169493 ->45.430317962s;pair02 is
23.356037974 ->12.742847161s (delta -10.613190813s). The descriptive median
paired delta is-0.652358035s,2/3 faster. In pair01, C/V nginx p99 is
432.05/157.27ms,Redis SET104.063/58.847ms,GET142.719/44.735ms,
PostgreSQL5144.393/15339.329ms. Candidate pair01 has70 nginx timeouts.
All returned arms have the recorded build/ELF/client+worker/five named-byte/
final pg_amcheck return codes0; candidates have verified1/trusted0 and
publication/restoration1/1/errors0. Retaining these failures is required;
client rc0 alone is not error-free service. No full five-pair decision is
made from this prefix. Pair02 control also returned23.356037974s,with
nginx p991320ms,Redis SET138.751/GET93.631ms,PostgreSQL7808.864ms and
58 nginx timeouts. Its build/ELF/validation and16 exported scalar codes are0.
The matched pair02 candidate has nginx p991220ms,Redis SET103.231/
GET119.615ms,PostgreSQL3561.75ms and zero recorded nginx request errors.
Its build/ELF/validation and16 exported scalar codes are0;verified1/trusted0,
publication/restoration1/1/errors0. Pair02 C/V host load1 maxima32.74/31.03
are retained. The slow/error-bearing control stays alongside every other
arm;no complete five-pair keep verdict is inferred from the changed prefix.

1875 pair00 records:119.531260006 ->209.754214262s,
delta+90.222954256s,0/1 faster. C/V p99ms are nginx763.78/763.51,
Redis SET108.095/193.023,GET138.879/90.047,PostgreSQL3430.498/3512.19.
Both arms have build/ELF/validation and16 exported scalar codes0;candidate
verified1/trusted0,publication/restoration1/1/errors0,and nginx request errors0.
Host load1 maxima33.13/32.74 are retained. The first pair alone was descriptive;there is
no full5-pair verdict or causal slowdown claim. The separate1867 instrumented
candidate entry/full diagnostic was successful;its debug93.284347778s is not
a control comparison or a gain.

1875 pair01 is now complete:control149.955998978 ->candidate113.454756365s,
delta-36.501242613s. Across two pairs,1/2 is faster and the descriptive median
delta is+26.8608558215s. Both pairs remain in the record,no full5-pair verdict.
Pair01 C/V p99ms:nginx1330/1140,Redis SET137.599/115.391,
GET91.519/119.487,PostgreSQL5898.556/2368.088. The control had60 nginx
timeouts;candidate request errors were0. Both have build/ELF/validation and16
scalar checks0;candidate verified1/trusted0,pub/restore1/1/errors0. Control
has no candidate publication. C/V host load1 maxima32.11/31.03 and vCPU
runqueue waits9824188.930255/9929456.181789ms are retained. The faster
candidate against this slow/error-bearing control does not justify exclusion,
repetition or a claim of a kept gain.

1888 is an **original-only, untimed counter entry diagnostic**, excluded from
M=30. Its [full result](next11-counter/original-witness-1888/result.json)
completed0 at2026-11-26T19:16:33.150075619Z. The retained
[hardware result](next11-counter/original-witness-1888/build-entry-result.json)
observes make PID/TGID22063 at the armed JIT entry;4710 prefix hits include
make1/python4532/busybox177. Full build/ELF/validation and16 exported scalar
return codes are0;five named-byte phases and final pg_amcheck are0.
The original loaded verified1/trusted0,publication/restoration1/1/errors0,
and nginx request errors are all0. Debug task138.624377728s;p99ms
nginx878.82,Redis SET466.431/GET129.407,PostgreSQL9908.623;host load1 maximum
33.13. These instrumented original-only values are not a candidate comparison.
Candidate1896/1897 remains discarded because all executable versions are
identical560B;no candidate publication/witness/timing is substituted.
This original-only completion adds no proposal or timed cohort;kept0 and
first-kept-gain null remain. New proposal1900 separately raises current N to36.

The named `after-withdraw` byte snapshot is taken inside the child **before**
actual outer restoration. It is not post-restoration byte evidence.
The loader's1/1 receipt records binding restoration, not physical retirement.
Site OPEN reports, finite hardware entry and intact finite outputs do not
prove equivalence, pointer lifetime, complete interleaving safety or isolation.
The frozen Linux-tools input is narrower than the requested kernel-subtree
case; no kernel-subtree improvement is claimed. This remains a measured
negative/incomplete gain result, with every refusal and failed attempt kept.

Candidate1908 full diagnostic returned0:instrumented build142.093119914s,
ELF/validation and16 scalar checks0,verified1/trusted0,publication/restoration
1/1/errors0. P99ms nginx779.52,Redis SET428.543/GET121.983,PostgreSQL6146.642;
nginx request errors0. Actual make22302 entry was established separately;
this debugger run is not a paired task-time gain or an additional timed cohort.

The unique counter cohort1921/trial1795728390957559202 was submitted after
committed candidate full evidence ef9924648d,with24GiB available and
unchanged AS12GiB/guest memory guard. It uses the prepared alternating ten
arms and the same all5/task-time keep rule. No confirmation or repeat was
submitted;current task-time verdict is pending.

1860 pair03 candidate returned14.832292803s;its control has not returned,
so it does not change the3-pair median (-0.652358035s,2/3 faster). P99ms
nginx1170,Redis SET123.967/GET105.151,PostgreSQL3458.616;43 nginx
request timeouts are retained despite rc0. Its16 scalar/build/ELF/validation checks0,verified1/trusted0 and
publication/restoration1/1/errors0 are retained,with host load1 max32.11
and vCPU wait10037300.890716ms. No cross-cycle comparison or gain is inferred.

## Returned build-arm increment (2026-11-26 22:32 UTC)

Three new control arms are retained with complete raw run outputs,exports,
serial archives and immutable window/progress snapshots in cohort1860,1875
and1921. Build/ELF/validation and all16 scalar statuses are0 for each;
nginx request errors below remain separate facts. None published a candidate.

| Job / new control arm | Build seconds | p99 ms: nginx / Redis SET / GET / PostgreSQL | nginx timeouts | Host load1 max / vCPU runqueue wait ms |
|---|---:|---|---:|---|
| 1860 / pair-03-image | 21.810012479 | 857.33 / 121.023 / 120.511 / 11060.448 | 42 | 30.08 / 11001950.629817 |
| 1875 / pair-02-image | 180.974299511 | 1490 / 143.743 / 121.023 / 4429.636 | 24 | 30.25 / 11228140.6237 |
| 1921 / pair-00-image | 156.472772183 | 1380 / 138.239 / 122.879 / 3751.487 | 78 | 30.25 / 11267328.608787 |

1860 pair03 is now complete:21.810012479 ->14.832292803 seconds,
delta-6.977719676 seconds. Candidate p99ms remains1170/123.967/105.151/
3458.616,43 nginx timeouts,host32.11;its verified1/trusted0 and publication/
restoration1/1/errors0 remain recorded. Four complete pairs have3/4 faster
and descriptive median delta-3.8150388555 seconds. The earlier slower pair
and all errors stay;there is no full five-pair keep verdict.

1875 still has only two pairs and median+26.8608558215 seconds;its new
control cannot be paired with another cycle. Counter1921 has only its first
control,no candidate or pair. All original cohorts continue once with no
load exclusion,tuning or repeat. Returned build rows are214;adding the three
separate service rows gives217. N/M remain36/30 for the build loop,37/31
inclusively,kept0/first-kept time null. Counter is already timing,so its
obsolete ready-for-timing count is cleared;no proposal is added or removed.

## Last current-time control returned (2026-11-26 23:31 UTC)

1860 pair-04-image completes0 at21.715357869 build seconds. All16
scalar statuses and build/ELF/validation,byte-integrity and final pg checks
are0;there is no candidate publication. Its nginx1388.09 requests/s and
p991490ms include33 request timeouts. Redis SET/GET p99 is123.199/
122.367ms and PostgreSQL5869.717ms. Host load1 max29.68 and vCPU
runqueue wait11056334.012285ms remain recorded without exclusion.

Complete raw run/exports,serial/archive and immutable windows/progress
are retained in next9-time/cohort-1860. The cohort has9 returned arms
and4 complete pairs;the last candidate has not returned. The descriptive
3/4 faster and median delta-3.8150388555 seconds therefore do not change.
No cross-cycle pairing,repeat or full five-pair keep verdict is inferred.
The build CSV now has215 unique rows;with three separate service rows
the combined record has218. Proposal/submission counts and kept0/null
remain unchanged.

## ID-map third pair and counter first pair (2026-11-26 23:35 UTC)

Two candidate arms complete0,each with16 scalar statuses and build/ELF/
validation,all captured named-byte phases and pg checks0. Both actually
load verified1/trusted0 and publish/restore1/1 with errors0. These facts do
not erase the nginx request errors. Full raw outputs,exports,serial/archive
and immutable windows/progress are retained in cohort1875 and1921.

| Job / new candidate | Build seconds | p99 ms: nginx / Redis SET / GET / PostgreSQL | nginx timeouts | Host load1 max / vCPU runqueue wait ms |
|---|---:|---|---:|---|
| 1875 / pair-02-upstream | 125.685519262 | 776.54 / 133.503 / 119.807 / 2684.458 | 8 | 29.68 / 11125176.121071 |
| 1921 / pair-00-upstream | 132.789791976 | 1280 / 134.911 / 118.015 / 4552.245 | 42 | 29.68 / 11179839.126132 |

1875 pair02 is180.974299511 ->125.685519262 seconds,delta
-55.288780249 seconds. Its control has24 nginx timeouts versus8 for the
candidate,host30.25/29.68;control p99ms1490/143.743/121.023/4429.636.
Across three pairs,2/3 are faster and descriptive median delta is now
-36.501242613 seconds. The earlier slower pair remains;this is not an
all-five result or a first kept gain.

1921 pair00 is156.472772183 ->132.789791976 seconds,delta
-23.682980207 seconds. Control p99ms1380/138.239/122.879/3751.487,
78 nginx timeouts and host30.25 remain beside the candidate values. This
is one complete pair only,no full five-pair median or keep conclusion.

Returned build rows are217;with the separate five service rows,total222.
N/M stay36/30 for the build loop and37/31 inclusively,kept0/first-gain null.
No cohort is repeated,excluded for load or changed;1860 remains9arms/4pairs.

## Current-time cohort closed; two further candidate arms (2026-11-27 00:36 UTC)

1860's actual trial receipt returns0 and ends at00:26:18.935991023Z.
The last pair is21.715357869 ->22.784957402 seconds,+1.069599533s.
Allfive pairs are now returned;3/5 are faster. The paired median delta
-0.652358035s passes the -0.108576789345s threshold from the control
median21.715357869s,but pair01 and pair04 are slower. The original all5
strictly-faster prerequisite therefore fails:withdraw/not kept. Allfive
verified candidate publications already restored1/1 with errors0. No extra
withdrawal or repeated cohort is requested. See the finished
[current-time report](next9-time/analysis.md) and
[full result/keep-rule application](next9-time/cohort-1860/result.json).

All10 arms have build/ELF/validation and16 scalar statuses0,including
named bytes and final pg checks. Nginx request timeouts total165 in
controls and168 in candidates;those errors are retained separately.

| Job / new candidate arm | Build seconds | p99 ms: nginx / Redis SET / GET / PostgreSQL | nginx timeouts | Host load1 max / vCPU wait ms |
|---|---:|---|---:|---|
| 1860 / pair-04-upstream | 22.784957402 | 1140 / 123.007 / 124.159 / 5079.778 | 55 | 31.96 / 11126103.846373 |
| 1875 / pair-03-upstream | 123.043520751 | 1630 / 140.415 / 111.231 / 3603.841 | 10 | 31.96 / 10571695.376071 |
| 1921 / pair-01-upstream | 136.163368217 | 1210 / 134.143 / 114.175 / 4047.348 | 20 | 31.96 / 10793872.441904 |

Allthree new candidates complete0 with16 scalar/build/ELF/validation/
byte/pg statuses0 and verified1/trusted0,publish/restore1/1/errors0.
The latter two lack same-cycle controls,so1875 remains3pairs/2faster/
median-36.501242613s and1921 remains1pair/-23.682980207s. Full raw,
exports,serial/archive and immutable windows/progress are retained for all.

The committed service fifth control66b1cab6e4 is also reflected in the
JSON/proposal/RQ7 aggregates;VERIFY owns its raw and already updated the
service CSV/body. It has p991380ms/36timeouts,host31.96 and no matching
third candidate yet. Build rows are220,service rows5,total225. Build
proposal dispositions now have11 closed without gain and2 timing open;
N/M remain36/30 and37/31 inclusively. Kept0/first-kept time null persist.
No new criteria,load exclusion,tuning,guest submission or repeat is added.
