# Case study 2: deciding-number record (RQ7, RQ5)

## Completed measurements

**Five build proposals have completed cohorts with negative paired medians:1623,1794,1860,1875,1921.**
This records retained measurements under the historical operator record9b2312e512,
without a rerun. Cohorts1875 and1921 subsequently completed. All-pairs agreement,0.5% magnitude
and confirmation thresholds do not select results. All raw data,request errors
and host load remain; every available result is reported.

The historical endpoint for this interval is cohort1623 (`stat-output-merge-r3`),
ending2026-11-25T03:25:42.965302738Z. From producer1452 starting
2026-11-24T20:16:05.177032180Z,the recorded interval to that endpoint is
**25777.788270558 seconds (7h9m37.788270558s)**. The correction is recorded
now;this does not claim the candidate was selected live at that earlier time.
Later1624 has a positive median and is independently reported;it is retained
beside1623 rather than used as an extra confirmation gate.

## Rule, setup and counting

Differences are candidate minus same-cycle control:negative for build time
and nginx p99,positive for PostgreSQL TPS. Every timing,request error,
verifier result and publication/restoration observation is reported beside
its numbers. The [historical rule](case2-keep-rule.json) and
[operator record](../../../../docs/user-instruction.md:2231) remain source
context; no median,agreement,magnitude or confirmation threshold selects
which observations are reported or which component publishes.
Incomplete cohorts retain their available observations and missing fields.
No rerun or load-based exclusion is performed.

Frozen kernel c6426300d83284b1a41d6fc039ca20944912e017,existing Native
image/base,4vCPU/2GiB guests,nginx/Redis/PostgreSQL and existing producer
remain unchanged. The Linux arm builds tools/lib/api/libapi.a with make -j4;
it is not a kernel image build. Libbpf builds tools/lib/bpf/libbpf.so.

There are36 build proposal records plus one VERIFY service proposal,37
total,and30 build timed submissions plus one service submission,31 total.
These include stopped,defective,incomplete and running submissions,not31
valid complete measurements. The canonical [versions.csv](versions.csv)
now includes the original31 entries,the five existing allocator proposals
and the existing service proposal;this adds no proposed version.

| Disposition of build proposals | Number |
|---|---:|
| Ordinary verifier refusal | 16 |
| Site-checker refusal after ordinary acceptance | 3 |
| Dependency/load failure | 1 |
| Identical generated code | 3 |
| Other completed or incomplete proposal records | 8 |
| At least one completed negative paired median | 5 |
| Timing still open | 0 |
| Total | 36 |

Reported measurements do not assert that a body remains installed after
the recorded per-arm restorations. Timing observations do not establish a
causal performance proof or a completed site/shared-layout proof.

## Every build cohort from retained data

Each vector is the recorded same-cycle V-C differences in seconds. Wrong-
scope/failed/stopped rows retain descriptive numbers without attribution.
Full per-pair control/candidate load and source paths are also embedded in
[versions.csv](versions.csv) and [rejudgement JSON](case2-cohort-rejudgement.json);
[CSV](case2-cohort-rejudgement.csv) provides the per-cohort table.

| Job | Paired differences s | Median s | Host load1 max range C / V | Recorded observations |
|---|---|---:|---|---|
| 1516 |  | — | 20.0–20.0 / 20.42–20.42 | not_measured: Both arms incomplete;no successful pair. |
| 1527 | +1.117921541 | +1.117921541 | 5.27–5.27 / 10.39–10.39 | reported: Median paired difference is positive. |
| 1533 |  | — | 23.96–23.96 / 31.03–31.03 | not_measured: Both arms incomplete;no successful pair. |
| 1578 |  | — | 28.38–28.38 / 16.49–16.49 | not_measured: Both arms incomplete;no successful pair. |
| 1612 | +2.975450026 | +2.975450026 | 7.1–7.1 / 6.65–6.65 | reported: Median paired difference is positive. |
| 1614 | -2.164042659, -0.422142938, +0.842617280, +0.074936191, +1.057036752 | +0.074936191 | 4.5–5.6 / 4.42–7.57 | reported: Median paired difference is positive. |
| 1623 | -2.296349310, -3.446669631, -0.310881336, +2.617862725, +1.098948415 | -0.310881336 | 3.89–8.41 / 4.95–6.74 | report: Median negative;all10 build/ELF/byte/pg checks0 and all5 publications/restorations1/1 errors0. Later1624 is independently negative evidence,not a confirmation gate. |
| 1624 | +2.054849835, -1.918523567, +0.303292494, +2.962058639, -4.833086950 | +0.303292494 | 5.03–7.11 / 4.54–6.52 | reported: Median positive;judged independently from1623. |
| 1638 |  | — | 9.76–9.76 / 10.25–10.25 | not_measured: Stopped startup failure;no successful pair. |
| 1647 | -14.967047777, +0.592579266, +1.530714973, +0.464696765, -1.021915527 | +0.464696765 | 7.31–16.83 / 8.76–15.35 | reported: Median positive;table-only loading/no separate entry evidence and runner failures also retained. |
| 1654 |  | — | 4.56–11.79 / 5.46–11.44 | not_measured: Missing lease adapter;failed arms,no complete comparison. |
| 1683 |  | — | 5.12–9.6 / 6.54–13.43 | not_measured: Trusted receive-path TCP WARN and failed arms,no complete comparison. |
| 1686 |  | — | 4.19–13.98 / 5.18–16.24 | not_measured: Incomplete W2 publication/build comparison. |
| 1701 | -7.412504781, -0.198271821, -1.800998916, +0.337703532, -1.474156251 | -1.474156251 | 5.92–7.65 / 4.76–6.93 | not_measured: Candidate scope outside build cgroup and publication.rc1;negative raw build median is not a measured candidate effect. |
| 1737 | -1.763933123, -1.732868559, +1.625341295, -2.063138531, +0.056271657 | -1.732868559 | 3.7–6.11 / 4.49–5.58 | not_measured: Operator/coordinator correction:rule scope outside build cgroup,candidate never ran in build. |
| 1739 | +1.266262536, -3.518244112, -1.444456874, +3.569489688, +1.299438428 | +1.266262536 | 4.05–9.19 / 4.15–11.72 | not_measured: Operator/coordinator correction:rule scope outside build cgroup,candidate never ran in build. |
| 1740 | +0.892476021, +0.031559410, -4.615492193, +0.222881756 | +0.127220583 | 5.49–9.19 / 6.29–11.72 | not_measured: Operator/coordinator correction:candidate never ran in build;failed arms retained. |
| 1741 | -0.380467809, -0.489534038, -0.514453858 | -0.489534038 | 4.25–20.07 / 4.49–11.57 | not_measured: Operator/coordinator correction:candidate never ran in build;failed arms retained. |
| 1742 | -1.778591369, +3.314221268 | +0.767814949 | 11.33–18.41 / 11.82–20.07 | incomplete: Stopped under duplicate startup publication defect;reach unknown,not a negative witness. |
| 1743 |  | — | 17.43–18.41 / 12.04–14.06 | incomplete: Stopped under duplicate startup publication defect;no complete successful pair. |
| 1759 | +40.180072104, -2.332510755, -6.700866613, +1.500699520 | -0.415905617 | 6.47–14.06 / 5.57–17.43 | incomplete: Mixed runner/duplicate startup publication;failed arms,not a complete integrity-passing cohort. |
| 1766 | +2.313944138 | +2.313944138 | 4.32–4.32 / 9.68–10.08 | incomplete: Stopped on invalid run_cnt criterion;one completed pair preserved,no full cohort. |
| 1771 | +0.924310442, +61.818167172, +38.334485137 | +38.334485137 | 4.98–22.25 / 5.05–22.56 | reported: Median positive;three complete pairs and failed remaining arms retained. |
| 1773 |  | — | 22.4–22.4 / 9.58–22.2 | not_measured: Post-build silent-progress defect;stopped-trial rows have no successful pair. |
| 1792 | +2.066878986, +18.476490675, -1.285576176, +16.944892179, -6.738567555 | +2.066878986 | 17.37–23.16 / 16.05–112.9 | reported: Complete cohort;median positive,reported. |
| 1793 | +2.366611443, +19.721027550, +8.580839015, -12.028289644 | +5.473725229 | 17.37–23.16 / 16.05–112.9 | incomplete: Last pair QMP failures;four-pair descriptive median positive,integrity/completion does not pass for full cohort. |
| 1794 | -23.676384587, -1.708308873, -9.950143188, +7.472688362, -0.188723871 | -1.708308873 | 11.6–112.9 / 13.22–23.16 | report: Complete cohort;negative median and all10 integrity/5 publication-restoration checks pass. The one slower pair is not a gate. |
| 1860 | -0.652358035, +27.935148469, -10.613190813, -6.977719676, +1.069599533 | -0.652358035 | 13.98–33.13 / 22.23–32.11 | report: Complete cohort;negative median and all10 integrity/5 publication-restoration checks pass. Two slower pairs are not a gate. |
| 1875 | +90.222954256, -36.501242613, -55.288780249, +22.143384435, -16.950225115 | -16.950225115 | 28.79–33.13 / 26.14–32.74 | report: Completed five-pair median task time is better than zero;integrity/publication/restoration pass. |
| 1921 | -23.682980207, +28.562804560, -9.216862515, +38.473939886, -0.176892355 | -0.176892355 | 18.27–30.25 / 16.18–31.96 | report: Complete10/10 arms;negative median and all10 integrity/5 verified publication-restoration checks pass. Request timeouts retained;bindings restored,not persistent installation. |

1623 integrity/build/ELF/byte/pg checks are0 in all10 arms and allfive
candidate publications/restorations are1/1 with errors0.1794 likewise
retains all10 successful arms and five verified publications/restorations;
its nginx timeouts8(control)/43(candidate),including the candidate pair02
PostgreSQL p9914224.991ms,remain reported.1860 retains all10 successful
arms and five verified publications/restorations;nginx timeouts165/168
remain reported. Their medians are respectively-0.310881336,-1.708308873,
and-0.652358035 seconds. Neither mixed pair signs nor those request errors
select results.1624 remains+0.303292494s,reported.

1701 remains not measured:its rule scope is the build sibling and candidate
publication.rc is1.1737/1739/1740/1741 remain not measured per the
coordinator correction:candidate bodies did not run in the build scope.
Stopped1742/1743 remain incomplete under the named publication defect;
zero registered-program run_cnt is never evidence of no direct calls.

## Every proposed version

OPEN means unresolved premises,not a complete safety proof. Refused or
code-identical proposals are unchanged by this timing-rule correction.

| Proposal | Target | Admission and entry/publication | Cohort decision |
|---|---|---|---|
| kernel-init-unroll4 | kernel_init_pages | normal/site -22: unsupported helper bpf_unspec#0; No candidate publication or entry observation. | No task comparison; refused. |
| filemap-retry-reset | filemap_get_entry | normal verified; site new_relaxation_site x2 (33 pending); No candidate publication. | No task comparison; refused. |
| atime-filter-order | atime_needs_update | -13: R9 untrusted_ptr_or_null_; No candidate publication. | No task comparison; refused. |
| stat-output-merge | vfs_getattr_nosec | -13: R1 untrusted_ptr_or_null_; site also new relaxation (77 pending); No candidate publication. | No task comparison; refused. |
| clockevents-compact-fallback | clockevents_program_event | -13: R6 trusted_ptr_or_null_; No candidate publication. | No task comparison; refused. |
| atime-filter-order-r2 | atime_needs_update | same nullable/untrusted pointer refusal (37 pending); No candidate publication. | No task comparison; refused. |
| stat-output-merge-r2 | vfs_getattr_nosec | same pointer refusal plus site new relaxation (77 pending); No candidate publication. | No task comparison; refused. |
| clockevents-compact-fallback-r2 | clockevents_program_event | same pointer refusal (38 pending); No candidate publication. | No task comparison; refused. |
| filemap-retry-reset-r2 | filemap_get_entry | normal verified; site source_protocol_order (39 pending); No candidate publication. | No task comparison; refused. |
| atime-filter-order-r3 | atime_needs_update | normal verified; site OPEN47; Published verified; hardware1603:216 prefix hits, including make. | 1516:not_measured median=unavailable; 1578:not_measured median=unavailable; 1612:reported median=2.975450026; 1614:reported median=0.074936191; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| stat-output-merge-r3 | vfs_getattr_nosec | normal verified; site OPEN86; Published verified; no separate candidate hardware-entry witness retained. | 1527:reported median=1.117921541; 1623:report median=-0.310881336; 1624:reported median=0.303292494; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| clockevents-compact-fallback-r3 | clockevents_program_event | normal verified; site OPEN46; Published verified; no hardware-entry witness;1533 both arms incomplete. | 1533:not_measured median=unavailable; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| filemap-retry-reset-r3 | filemap_get_entry | normal verified; site source_protocol_order (39 pending); No candidate publication. | No task comparison; refused. |
| slab-free-fastpath-order | slab_free | original/candidate -13 pointer provenance, R5/R1 invalid memory; No candidate publication. | No task comparison; refused. |
| free-to-pcs-cached-capacity | free_to_pcs | candidate verified; original -22; site OPEN/write-set premises; Table-only load/publication; no binding or separate workload-entry witness. | 1638:not_measured median=unavailable; 1647:reported median=0.464696765; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| alloc-from-pcs-node-first | alloc_from_pcs | candidate verified; original -22; site OPEN; Executable code identical; not published/timed. | reported identical generated code; not a refusal or a speed result. |
| kmem-cache-free-single-load | kmem_cache_free | ordinary/site not run or reported; Executable code identical; not published/timed. | reported identical generated code; not a refusal. |
| handle-mm-fault-single-vmflags | handle_mm_fault | both -22 invalid func unknown#3216/#3480; No candidate publication. | No task comparison; refused. |
| w2-request-lease | 31-entry W2 set | 11 verified,19 rejected,1 missing-literal load failure; mixed trusted publication; 1654 missing lease adapter;1683 trusted tcp_recvmsg_locked emitted TCP seq WARN twice. | 1654:not_measured median=unavailable; 1683:not_measured median=unavailable; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| w2-no-recvmsg | 30-entry W2 set | 11 verified,18 trusted,1 __tcp_transmit_skb staging-literal ENOENT; 1686 incomplete;1701 loader in case4-database, build in sibling case4-build;publication rc1. | 1686:not_measured median=unavailable; 1701:not_measured median=-1.474156251; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| ra-async-grow-double | page_cache_async_ra | candidate verified/site OPEN; original -22 inode offset -656; Repaired hardware1787 positive:1 prefix entry,make1. | 1737:not_measured median=-1.732868559; 1740:not_measured median=0.127220583; 1742:incomplete median=0.767814949; 1792:reported median=2.066878986; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| ra-sync-grow-double | page_cache_sync_ra | candidate verified/site OPEN; original -22 inode offset -656; Repaired hardware1788 positive:3 prefix entries,make1. | 1739:not_measured median=1.266262536; 1741:not_measured median=-0.489534038; 1743:incomplete median=unavailable; 1793:incomplete median=5.473725229; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| select-task-rq-fair-sync-stay | select_task_rq_fair (scheduler/wake placement) | original -13 PC51 cpumask.bits; candidate -13 PC48 cpus_ptr+792; Original sampler reach only; candidate refused, never published. | No task comparison; refused. Wake placement is this proposal, not an extra proposal. |
| slab-fresh-first | ___slab_alloc | both -13: R1 scalar/R8 untrusted pointer;231/354 pending; no frozen text binding; Candidate never published. | No task comparison; refused. |
| dlookup-hash-first | __d_lookup_rcu | original -22 referenced/trusted R1 required; candidate -13 untrusted R1; Candidate never published. | No task comparison; refused. |
| qspin-pending-queue-early | queued_spin_lock_slowpath | both -22 pointer offset -34359738368,PC58/52; Original sampler reach; candidate never published. Stop-all-vCPU sampling biases spin share. | No task comparison; refused; no expected effect inferred from sample share. |
| idmap-one-extent | map_id_range_up | -2 missing cmp_map_id;0 instructions processed; No candidate publication/entry. | Dependency/load failure, not an instruction-level verifier refutation; no task comparison. |
| avg-vruntime-nice0-divide | avg_vruntime | verified; site OPEN20,0 failures; Hardware1768:7 actual entries (make/cc1/gcc/sh), despite615 observations with run_cnt0. | 1759:incomplete median=-0.415905617; 1771:reported median=38.334485137; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| idmap-inline-search | map_id_range_up | original/candidate verified; site OPEN32,0 failures; Hardware1786:1194 prefix hits,make1. | 1766:incomplete median=2.313944138; 1773:not_measured median=unavailable; 1794:report median=-1.708308873; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| lruvec-inline-state-wrapper | lruvec_stat_mod_folio (folio/lruvec) | -22 PC74 offset_bounds: -2147483648 on trusted_ptr_;139 pending; Original1824 actual make15981 before new C; candidate never published. | No candidate timing; refused. Folio and lruvec name the same proposal. |
| filename-success-first | filename_lookup | ordinary control -13; verbose -28 truncated23,304,974B,terminal cause unknown;site rejected/2 pending; Original1834 actual make7858; candidate never published. | No candidate timing; refusal category not resolved beyond retained control. Original32 nginx timeouts retained. |
| rwsem-postdecrement-waiters | up_write | -13 PC59 R3 bitwise |= on pointer;91 pending; Original1841 actual make7791; candidate never published. | No candidate timing; refused. |
| time-queried-xor | current_time | original/candidate verified; site OPEN8,0 failures; Candidate1852 actual make9724,full diagnostic rc0. | 1860:report median=-0.652358035; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| idmap-single-id-count1 | map_id_range_up | original/candidate verified; site OPEN32,0 failures; Candidate1867 actual make10898,full diagnostic rc0. | 1875:report median=-16.95022511500001; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| counter-signfold-abs | percpu_counter_add_batch | original/candidate verified; site OPEN36,0 failures; Original1888 actual make22063 (4710 prefix); candidate generated bytes identical560B. | reported;no candidate publication/witness/timing. Original1888 full instrumented diagnostic0 (19:16UTC),not a candidate comparison/gain. |
| counter-two-sided-threshold | percpu_counter_add_batch | ordinary original/candidate verified;candidate siteOPEN38/0failures;C-original560B/candidate480B; Original1888 positive before C;candidate1908 hardware make22302 and full diagnostic0;verified1/trusted0,pub/restore1/1/errors0. | 1921:report median=-0.176892355; operator median rule9b2312e512;paired differences/host load in case2-cohort-rejudgement.csv |
| tcp-poll-established-likely | tcp_poll (nginx, VERIFY) | ordinary/site both -13 nullable rcu_untrusted_socket_wq (PC137/132);120 pending; Original1882 and trusted1895 actual nginx152 entry;1895 full diagnostic0/trusted1,publication/restoration1/1,47 instrumented nginx timeouts retained. | 1903 keep10arms/5pairs;nginx p99 paired differences[390,-981.28,-370,-87.8,218.26]ms,median-87.8ms;all10 integrity/5 publication-restoration checks pass. Timeouts control195/candidate106;trusted unverified,not persistent installation. |

## Separate service cohort1903

VERIFY's original nginx p99 cohort1903 completes10/10 arms and5/5 pairs,
parent returncode0. Paired differences(candidate minus same-cycle control)
are+390,-981.28,-370,-87.8,+218.26ms;median-87.8ms. All10 observed integrity
and all5 candidate publication/restoration checks pass. report under operator
record9b2312e512. Three faster pairs are descriptive,without selecting results.

| Pair | Control p99 ms | Candidate p99 ms | V-C ms | Timeouts C/V | Host load C/V |
|---|---:|---:|---:|---|---|
| 0 | 1120.0 | 1510.0 | 390.0 | 0/16 | 31.03/32.11 |
| 1 | 1420.0 | 438.72 | -981.28 | 62/32 | 29.68/30.25 |
| 2 | 1380.0 | 1010.0 | -370.0 | 36/18 | 31.96/28.87 |
| 3 | 1000.0 | 912.2 | -87.8 | 70/40 | 26.14/28.79 |
| 4 | 871.74 | 1090.0 | 218.26 | 27/0 | 22.57/22.97 |

Timeouts total195 control/106 candidate;connect/read/write/HTTP errors0.
Every arm and host load is retained. Candidate remains trusted unverified;
ordinary/site refusals remain. Per-arm bindings were restored;this selection
is not a verified-safe gain,statistical significance or persistent installation.
Service p99 is reported separately from build task time. Midrun snapshots
do not show allthree services active throughout.

Source:VERIFY committed4bb9b583b4,
[complete decision and per-arm checks](verify-service-tcp-poll-20261126/cohort-1903/result.json),
[paired differences](verify-service-tcp-poll-20261126/cohort-1903/paired-differences.csv)
and [service arm CSV](case2-service-cohort-arms.csv).
There are230 retained build-arm rows and10 service rows,total240.
1921 has10/10 returned arms and5/5 complete pairs;its median paired
difference is-0.176892355s and all integrity/publication checks pass.
The five negative-median build proposals and historical endpoint interval
stay as recorded above;this is one additional reported trusted service proposal.
No submission/proposal count changes or rerun.

## Evidence limits

Raw outputs and immutable timing snapshots are retained. The current
record reports measurements and diagnostic fields without publication
selection labels. Missing execution evidence stays unknown;hardware entry
witnesses are finite untimed prefixes,not full-run frequency or branch
counts. The stop-all-vCPU sampler overrepresents spinning vCPUs. Named
after-reported byte snapshots precede outer restoration;restored bindings
do not prove physical retirement. Host contention and every service error
stay beside the outcome;none is removed to improve a result. No image,
kernel,benchmark setting,paper or published six-number definition changes.


## 2026-11-30 proposal 1875: both phases in one boot

| Workload | Original s | Per-cgroup split s | Split minus original s | Difference % |
|---|---:|---:|---:|---:|
|linux-kernel|315.402338|173.177773|-142.224565|-45.093|
|llvm|435.891125|290.693888|-145.197237|-33.310|
|npm|211.059170|103.026302|-108.032868|-51.186|

Job 2923 (a7bd215386), one four-vCPU/12288-MiB Native guest: the
original phase runs first, then the split. All three workloads run
concurrently in each phase. Original starts are 2.58 s of guest uptime;
split starts are 439.81–439.82 s. Their all-three overlap is respectively
213.99 s and 103.54 s. Linux uses the retained Linux 7.1.8 tinyconfig plus
make -j4 vmlinux workload; LLVM builds LLVMCore with four jobs; npm runs the
same CLI test suite. The earlier separate-workload cohorts remain separate.

Both phases use the same three read-only workload disks and cgroup paths,
with fresh independent writable overlays and build outputs. No cache flush
is performed. The second phase can reuse guest page cache and executable
pages read by the first; host cache residency is unmeasured. Original
outputs remain in their first overlays and are not reused as split build
outputs. Phase order and ordinary shared host contention stay in the
observations; the design is a sequential within-boot comparison.

The split publishes 1875 only for Linux and LLVM cgroups. Each publisher
loads one actual trusted program and records one entry published/restored,
with zero errors. npm stays in its original sibling scope and also becomes
51.186% faster. Thus the measured wall-time differences above are retained
observations, not isolated causal gains from the component. Linux/LLVM ELF
validation returns 0 in both phases; npm completes 107/107 suites with the
same 105 pass/1 fail/1 skip and 4207 pass/1 fail/2 skip assertions (4210).
The suite status 1 is retained independently of controller/wrapper status 0.

[All six rows](scope-1875-results.csv) and the
[full setup, overlap and resource record](scope-1875-analysis.md) carry the
remaining values. This section fulfills the 13:30 comparison request using
that actual boot; it starts no new guest and removes no earlier result.


## 2026-11-30 NEXT_BUDDY: default, global and nginx scope

| Setting | nginx requests/s | nginx p99 ms | PostgreSQL TPS | PostgreSQL average ms |
|---|---:|---:|---:|---:|
|global-off|15379.62|98.63|51286.705400|4.875|
|global-on|16235.99|52.91|54286.696209|4.605|
|nginx-on-postgres-off|9001.65|98.69|24978.404606|10.009|

The exact requested feature-on body (8e502f9c40) already ran in job 2936,
with all three settings in one four-vCPU/8192-MiB guest. nginx server and
client belong to sched-nginx, PostgreSQL server/client to sched-postgres.
The split publishes the body only for nginx's cgroup; PostgreSQL retains
the default. Global-on publishes that same body globally. Both publishers
load one actual trusted program and publish/restore one entry with zero
errors; six timed commands and three phase controllers return 0. Every
nginx/pgbench error counter is 0. The upstream Arm gains/regressions remain
motivation, not results for this host.

nginx uses 200 connections/four threads; pgbench uses scale 1, read-only,
250 clients/four threads. Each setting has five seconds of warmup and
20 seconds timed; observed overlaps are 20.79/20.14/20.16 seconds. Phase
order is default, global-on, then split; services and database persist in
that one guest. Normal host contention and sequential state remain in the
observations. This completed cohort reports higher throughput for both
applications globally and lower throughput in the split; every value stays.

[All six rows](../../../perf/realtime/scheduler-scopes-20261130/results.csv)
and [setup/publication/resource record](../../../perf/realtime/scheduler-scopes-20261130/analysis.md)
are the completed execution for the 13:30 request. This summary adds no
repeat of the same cohort and makes no causal claim independent of order
or host contention.
