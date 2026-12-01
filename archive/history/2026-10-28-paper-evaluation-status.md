# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this workstream.

EV handoff to WK (2026-10-17): two corrected crypto controls pass 20 jobs/
368,640 authenticated-encryption pairs; one cold/six active faulty loads
reject. The initial native client setup failure is retained. No crypto policy
benefit or counter result is claimed; six comparison arms remain WK work.
Five analyses/11 CSVs: `experiments/eval/*/crypto-*`; fixed raw snapshot
`results/ev-eval-20261017-42/ev-handoff/`. The five RQs stay unchanged.

Latest dynamic-pool control (2026-10-17): a C client of libsodium retains
its first buffer while growing 1→8→32→64 and shrinking 8→1. Eight KVM boots
pass 80 jobs/13,565,952 updates/1,656 COW checks/4,140 probes;
all 8,832 allocations are freed. With all 339 functions installed, two
ordinary reversed-order triples retain 62.2–66.9% lower initial/returned
one-buffer cost and 19.8–25.1% lower eight-buffer cost. Separate counters
confirm false returns at 1/8, true at 32/64 with map_count≥128, and zero
locked hits. High-map/locked timing differences get no merge-deferral credit;
copy variation, extra VMAs and prior ENOMEM/state-recovery limits remain.
Thirty active faulty loads reject before 5,898,240 measured updates in
fresh commands; only 40/60 loaded requests intersect timed loops.
Five analyses/23 CSVs: `experiments/eval/*/resize-*`; raw
`results/ev-eval-20261017-41/`. No new per-call price, confidence interval,
source policy, scheduler policy or whole-image batch.

Prior retained-state control (2026-10-17): the existing full-C ordinary-memory
proposal now has a same-process resource control with all 339 functions
installed. Eight KVM boots pass 64 jobs/2,097 checks/4,407 entry observations/
48 COW children/1,152 sampled child page stores; all eight arenas are freed.
All three revised-policy boots retain 33/45 arena/total maps and ENOMEM at
limit 37 after all 339 native entries restore. Ordinary protection pairs
repair 17/29 and allocation under the same limit; five native/unchanged-copy
controls pass. A 192-probe limit sweep records sampled outcomes, not an exact
threshold or physical-memory-pressure result. Parent parked during code action;
no in-flight-call/state-inverse or new timing claim. Five analyses/17 CSVs:
`experiments/eval/*/cohort-state-*`; raw `results/ev-eval-20261017-40/`.
EV39's conditional unlocked benefit and all previous negatives remain. No
new source policy, scheduler policy or whole-image batch.

Prior integrated usefulness (2026-10-17): the existing full-C ordinary-memory
proposal is verified and switched with all 339 linked functions on the retained
context8459 image, keeping the other 338 source/authority pairs unchanged.
Eight KVM boots pass 80 jobs/11,304,960 measured updates/14,490 COW checks/
4,140 access probes; all 690 allocations are freed. Two ordinary reversed-order
triples retain 58.5–62.3% lower unlocked one-worker batch cost and 92.9–93.8%
lower cost per aggregate update with four workers. Unchanged-copy variation,
locked zero-hit cases and a 0.7283x locked copy ratio remain; no benefit is
credited without target calls. Separate counters confirm both bodies on all
four CPUs, with matching entry/return totals and no decode/recursion loss.
Five cold/30 active faulty-body refusals precede 4,915,200 measured updates
before next publication; native restoration passes fresh-buffer work, not a
state inverse. Only 26 of 60 loaded requests intersect measured loops. Five
analyses/26 CSVs: `experiments/eval/*/cohort-policy-*`; raw
`results/ev-eval-20261017-39/`. No new per-call price, general application
benefit, source policy, scheduler policy or whole-image batch. The resource/
ENOMEM counterexample and earlier coverage scopes remain.

Prior execution coverage (2026-10-17): the current RT context image installs
339 functions in one journal. Two KVM boots pass 64 fixed jobs/1,583 checks/
678 entry observations with native-equal fixed output. Counters record 147
fixed-window entries, including 86 non-scheduler functions and 115 canonical
BusyBox members; 153 entries have hits in any phase. Installed canonical
membership is 130/1,012. Of 57 functions new to EV's prior cohort, 55 record
fixed-window hits. The 20 directory groups are not complete subsystems; fixed
historical denominators remain explicit. Observer recursion skips total 213
(91 native/122 compiled), all on three already observed lock functions:
counts are lower bounds, not exact application call multiplicities. No new
cost estimate, timing study or changed-policy benefit is claimed. Five
analyses/16 CSVs: `experiments/eval/*/linked-coverage-*`; raw
`results/ev-eval-20261017-38/`. Earlier ordinary-memory benefit and resource
limits retain their different-image scope; no scheduler policy or whole-image
batch. RT's pre-existing 339 links are not credited as new EV links.

Prior resource/state control (2026-10-17): eight KVM boots pass 64 fixed
jobs/407 controller checks/48 COW children/1,152 child page writes; all eight
arenas are freed and fixed outputs match. The existing full-C ordinary-memory
proposal retains 33/45 arena/total VMAs versus 17/29 for native and unchanged
compiled controls. Lowering the mapping limit to 37 causes ENOMEM in all three
revised-policy boots; real native-code restoration preserves data but leaves
the same VMAs and ENOMEM. Ordinary protection pairs repair this known layout
and restore allocation at the same limit. The 16 extra VMAs contain 3,072 bytes
of structure payload, excluding other metadata. Five cold faulty-body loads
reject; the separate resource-error recovery restores code, not arbitrary
state. The parent is parked during restoration; no in-flight-call proof or
new throughput claim. Five analyses/13 CSVs: `experiments/eval/*/catalog-state-*`;
raw `results/ev-eval-20261017-37/`. The earlier unlocked benefit and negative
application/resource controls remain. No scheduler policy or whole-image batch.

Prior current-image call-cost evidence (completed 2026-10-17): eight KVM boots
pass 80 jobs, 9,830,400 measured updates and 12,600 COW checks;
all 600 allocations are freed. Two observed pairs retain 1,311,969 call spans/
122,880 samples with 31 context-switch exclusions. Original/native previous
medians are 40/30 ns and next 30/30 ns; revised false-return spans are 50 ns.
Probes warm fields; complete caller-to-caller cost and interrupted-call tails
remain open. Ordinary unlocked batch cost falls 58.5–60.5% with one worker and
94.5–94.9% per aggregate update with four. Locked cases have zero target calls;
a 0.5740x four-worker ratio still appears in one pair, retaining substantial
variation without policy-benefit credit. Only 13 of 48 loaded requests intersect
measured loops; the 250.690 ms native heartbeat outlier remains. Twenty-four
active plus four cold faulty-body refusals precede passing application work.
Five analyses/23 CSVs: `experiments/eval/*/catalog-call-*`; raw
`results/ev-eval-20261016-36/`. Same current image and existing ordinary-memory
proposal; no scheduler policy, new source change or whole-image batch.

Prior ordinary-memory usefulness evidence: the existing C-source proposal is
relocated, freshly verified and switched live on the coherent catalog8459
image. Nine primary KVM boots pass 72 jobs, 11,628,288 updates,
11,519 COW checks and 216 access probes; all 36 allocations are freed.
Resident-window rate-ratio bounds are 13.62–14.80x and 14.07–15.35x,
with unchanged-copy bounds including 1. They cover block-edge uncertainty,
not statistical confidence. Both bodies execute on CPUs 0/1/2/3; default locked
control zero calls. All 192 trial requests intersect work blocks; 12 actual
faulty-body refusals leave at least 405,760 updates before next retarget and
444,096 updates pass on the same allocations after actual native restoration.
One initial diagnostic boot retains two stale-operation-ID refusals before
body verification; generic relocation repairs the test input, not the verifier.
Five analyses/26 CSVs: `experiments/eval/*/catalog-memory-*`; raw
`results/ev-eval-20261016-35/`. Only one ordinary entry is replaced. That run supplied no
memory per-call price; the later observations appear above. No state inverse or whole-image batch;
earlier negative/resource-limit cases remain.

Prior current-cohort evidence: eight KVM boots pass 256 fixed jobs with 282
installed entries; 93 execute in fixed windows, including 60 canonical BusyBox
members and 32 non-scheduler entries. The new set_task_cpu binding executes;
no scheduler policy is used for usefulness. BusyBox costs 0.979–1.098x native,
accounting 1.392–1.674x, workers 0.871–2.115x. A separate pair retains 7,808
filesystem spans: native/compiled medians 80/60–70 ns and 100/100 ns. Loaded
ordinary retarget medians are 16.483–26.159 ms; all heartbeat tails remain.
All 2,256 healthy admissions and 2,256 entry observations pass, with bounded
scalar-probe refusal/stale preservation/restoration checks. Analyses/26 CSVs:
`experiments/eval/*/catalog-cohort-*`; raw `results/ev-eval-20261016-34/`.
That cohort used unchanged bodies; the later current-image policy measurement
appears above. Earlier negative cases and state-recovery limits remain below.

Prior continuous-stream evidence: four persistent callers span all 192 actual trial requests
(96 retargets/96 unchanged selections), 12 faulty admissions and six native
restorations. Nine KVM guests pass 72 jobs/13,122,688 stream updates; all 36
allocations are freed. Both bodies execute on CPUs 0/1/2/3; locked control
zero calls. Unlocked resident-window rate-ratio bounds are 13.02–14.19x and
13.37–15.42x, with unchanged-copy bounds including 1. These cover block-edge
uncertainty, not statistical confidence or future speedup. Request/operation
outliers remain 80.681/175.087 ms; restoration takes 128.682–143.247 ms while
work continues. At least 396,928 updates complete after refusals before next
retarget and 459,200 on the same allocations after actual native restoration.
Analyses/23 CSVs: `experiments/eval/*/stream-*`; raw
`results/ev-eval-20261016-33/`. No executing faulty-body, state-inverse,
whole-subsystem or universal disruption claim. Earlier negative cases remain;
no new source policy or whole-image batch.

Prior corrected per-call evidence: corrected one/four-worker observations retain 1,311,969
paired function spans on CPUs 0/1/2/3, with 31 context-switch exclusions.
Original/native medians are 40/30 ns for previous-VMA checks and 30/30 ns for
next-VMA checks; revised false-return medians are 50 ns. The application gain
is therefore not a faster predicate: two ordinary pairs retain unlocked cost
reductions of 59.8–59.9% (one worker) and 92.7–95.0% per aggregate update (four).
Probes warm fields and perturb timings; this is no universal compiler price.
Eight primary KVM guests pass 80 jobs/9,830,400 measured updates; four initial
observer guests remain diagnostics after a Boolean argument-width review
correction. Only 14 of 48 primary requests intersect measured loops; 24 active
faulty-body refusals retain successful work before next publication.
Analyses/22 CSVs: `experiments/eval/*/exec-call-*`; raw
`results/ev-eval-20261016-32/`. Existing negative cases and state-recovery limits
remain; no new source policy or whole-image batch.

Prior independent-process evidence: independent exec-started guarded-memory clients reach the
existing ordinary-memory proposal on CPUs 0/1/2/3 with one mm user. Eight KVM
guests pass 80 jobs, 11,304,960 measured updates, 2,826,240 warm-up updates,
14,490 COW checks and 4,140 access probes. Unlocked measured batch cost falls
60.5–61.6% for one worker and 92.8–93.7% per aggregate update for four workers.
Only two ordinary triples, one fixed sample/body/case/boot and variable
unchanged-copy controls; the large four-worker result is workload-specific.
Locked cases still have zero target calls. Thirty active plus five cold actual
faulty-body refusals leave healthy work passing before next publication.
Only 22 of 60 requests intersect measured loops; heartbeat tails remain.
Analyses/21 CSVs: `experiments/eval/*/exec-*`; raw
`results/ev-eval-20261016-31/`. Fresh worker groups do not establish recovery
of old state. Same earlier image/full-source proposal; no new policy or whole-image batch.

Prior concurrent-client controls: six KVM guests pass 60 jobs, 6,881,280 guarded updates,
840 buffer COW checks and 1,260 access probes under one/four fork workers and
one/four worker threads. There is no demonstrated new concurrent-client benefit.
Locked cases and unlocked fork workers make zero selected-entry calls;
unlocked threads reach both bodies, but all observed returns are true with
multiple mm users, outside the agent's single-user guard. Only CPUs 0/3 have
four-thread target calls. Thirty-five of 36 requests intersect timed loops;
983,040 fresh-buffer updates pass after native restoration. Three cold actual
faulty-body refusals are separate from the earlier active-refusal result.
Analyses/18 CSVs: `experiments/eval/*/concurrency-*`; raw
`results/ev-eval-20261016-30/`. Allocation history and timings differ from the
positive case; no new policy or whole-image batch.

Prior balanced usefulness evidence: the existing ordinary-memory proposal is measured in
balanced shuffled order on the same live libsodium allocation. Sixteen KVM
guests pass 128 jobs, 33,816,576 updates, 16,640 COW checks and 96 access probes.
Unlocked revised/original geometric paired ratios are 0.4020/0.3825 across two
ordinary boots; unchanged-body controls are 1.0030/0.9752. Default locked batches
have zero target calls and no demonstrated benefit. Two warm/measured batches
follow each of 24 active faulty-body refusals before the next publication;
native restoration work uses the same allocation. Analyses/CSVs:
`experiments/eval/*/balanced-*`; raw `results/ev-eval-20261016-29/`.
Only two ordinary boots per configuration/comparison; correlated batches are
not independent boot replicates. This uses the earlier memory-policy image.

Prior separate results retain four filesystem entries under 430,080 ramfs/tmpfs
creations, all-four-CPU inode/statx paths and open/unlinked-file continuity;
large variation including a 5.037x tmpfs case remains. They also retain
16 procfs credential/mount cases matching
allow/EPERM/ENOENT, three observed ordinary driver entries, packet
switch/unchanged-selection controls and the 281-entry cohort's 92 observed
entries/59 canonical BusyBox members. Proc observers retain an initial
return-width mistake and corrected 743,706 returns. Per-call costs keep their
original scopes; these are finite cases, not whole-subsystem/security coverage.

Usefulness remains conditional on explicit unlock. Earlier pool-size controls
show 10.5–17.0% lower cost at eight allocations and regressions at larger pools;
those timers exclude COW, unlike the balanced batches. No new source policy is
proposed in this step. Full-subsystem execution,
broad application benefit, all-entry per-call costs and general state recovery remain open.
Earlier ENOMEM after memory-code rollback and the inherited 2,048-subprogram
cap remain. No scheduler policy is used for usefulness.
