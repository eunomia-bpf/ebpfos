# Delayed named offers retain their original source capability

The generic named `offer_view` now duplicates its source fd before publishing
its number. A matching ACK releases that private CLOEXEC lease. Failed send,
malformed/error ACK or timeout closes the channel and retains the source until
`join` drains the complete workload tree. Controller unlink, journal commit,
candidate retirement and subsequent fd reuse cannot invalidate a queued offer.
An incomplete drain retains its leases and refuses another workload start.
Only cold handoff/drain code changes; ordinary component calls gain no operation.

The corrected fixture **fails against the old controller and passes against
the fixed controller in KVM**. It waits for the actual10-second timeout, then
for ordinary flushed replies showing producer unlink/commit/retirement, a fresh
eager reload, and another unlink/commit/retirement. The old receiver gets
`EBADF` and its root exits99. With the fix it imports original version3, appends
the receiving lease, gets `EPIPE` solely when replying on the closed ACK channel,
trials and restores the view, then delegates it to both existing SQLite groups.
The receiving lease remains owned despite the failed ACK; receipt itself never
selects code. An initial mapping gives one minor fault on the first user read
and the original file byte, matching separate native and distinguishing the
original policy from eager population. A late ACK establishes no successful
handoff;the shared reader permits only that checked source's *possible* version,
and actual observed entries provide execution evidence.
[All late receipts](../../archive/experiments/rt-live/late-offer-20261019-01-data/late-receive.csv),
[named journal](../../archive/experiments/rt-live/late-offer-20261019-01-data/live/named-commands.csv).

There are eight boots: one initial fixture-error pair, one corrected old-controller
failure pair, and two accepted fixed-controller pairs, observed and probe-free.
The initial byte-check macro shadowed the byte variables;native failed that
check, so neither initial arm receives acceptance credit. Both initial compiled
arms reproduce stale `EBADF`. The corrected native passes. The corrected
application binary, database, image and common candidate inputs match across
old/fixed runs;only controller changes. No timeout was shortened or return value
injected. KVM records the retirement/reload barrier;exact numeric fd reuse is
forced by the host controls, not independently traced in these guests. The two fixed pairs share identical common inputs.
[Boots](../../archive/experiments/rt-live/late-offer-20261019-01-data/boots.csv),
[input hashes](../../archive/experiments/rt-live/late-offer-20261019-01-data/inputs.csv).

Across the four accepted boots, two persistent process groups complete **40 CLI
batches/2,160 query results**,128 compatibility checks,72 VMA/unmap checks,
128 failed-open/retry checks,16 worker trial/alias records and8 stdout/hash
comparisons. All20 paired application windows overlap. Both groups share the
same67,268,608-byte read-only inode;query outputs and database hashes match
separate native Linux. Their independent owners trial/restore received original
and retained eager views while keeping file aliases valid.
[Summary](../../archive/experiments/rt-live/late-offer-20261019-01-data/summary.csv),
[checks](../../archive/experiments/rt-live/late-offer-20261019-01-data/checks.csv),
[application results](../../archive/experiments/rt-live/late-offer-20261019-01-data/applications.csv).

The observed guest records **1,210 compiled workload calls**, including1,136
ordinary CLI/loader calls through original version3 and eager version2, with both
exports/versions witnessed in both groups. The root makes two calls through the
late original view. Slots3/4 and application labels1/2 are distinguished from
actual component versions3/2. Version4 is loaded and retired to exercise producer
reuse, but gains no workload execution credit. The probe-free guest provides
lifetime/control evidence, not fabricated call counts or per-call timings.
[Actual entry attribution](../../archive/experiments/rt-live/late-offer-20261019-01-data/entry-attribution.csv).

In each fixed compiled guest, the timeout receipt retains one source lease;
`join` releases it only after complete descendant drain and reports zero left.
Before delayed receipt, the probe-free status still finds the original version3
program IDs after all producer candidates retire. Final status finds ENOENT for
all eight root program IDs per guest. The observed guest detaches its eight
probes before final lookup. This observes reference release, not physical JIT
page reclamation. Host controls additionally force source-fd reuse to a different
file and retain a private source lease across leader exit until a detached
child drains. **94 host controls pass;one archived-manager fixture skips**.
[Leases](../../archive/experiments/rt-live/late-offer-20261019-01-data/offer-leases.csv),
[lifetimes](../../archive/experiments/rt-live/late-offer-20261019-01-data/lifetime.csv),
[host controls](../../archive/experiments/rt-live/late-offer-20261019-01-data/host-controls.csv).

Two existing syscall export names;**new linked names0**. The referenced72c8ca0cd
ledger remains a frozen3,696-name baseline, not a new whole-image census.
Per-call cost remains unmeasured. No new application price is claimed from these
one-block controls;the prior [4.88%/5.37% bounded benefit](live-delegation-20261019-01-analysis.md)
remains separate. Full PoCs5/6, independent compiled mutable algorithms, layout
migration and joint shared-write inversion remain unaccepted. Representation is
unchanged;native lower VM/SQLite synchronization, lock order, ownership and
callback behavior are retained. In-flight selection is only at cooperative idle
boundaries;held kernel frames and queued compiled callbacks are untested.
No kernel, verifier semantics/budget, native registration or KOperation changes.

Raw: `results/rt-late-offer-20261019-01/`. Existing image28f4a530b0,
Linux7.1.8/LLVM18.1.3, FILE_LOCKING=y, CONFIG_NET=n;image SHA256
`353d4ca3cbd1408864b5ea2d4334862bf906579ec82a4960ff2138ff0789f2b2`.
The inherited2048 subprogram ceiling differs from upstream256 and is unchanged.
Retained controller receipts identify clang++18, and candidate admission is reused
from the bounded catalogue;this step does not claim new compilation/admission.
All guests use `tools/rt.py run` with named commands, one guest at a time. The
fixture's `--late-offer` is data/application coordination, not a separate runner.

Read outputs without booting or compiling:

```sh
python3 experiments/rt-live/late-offer/analyze.py \
  --raw results/rt-late-offer-20261019-01 --out /tmp/rt-late-offer-readback
```

Input/output ZIP bundles retain binaries, SDK, catalogues, image and complete
failure/success outputs;the initial bad fixture and old source/header/controller
are preserved separately inside them. Member SHA256/CRC and exact CSV readback
are checked before retiring pushed scratch. Each extracted CSV is below1MB.

Landed runtime/evidence: `4799e7234`. After push, retired 3,915
own regular files/1 symlinks (147,792,544 logical bytes).
All22 core CSVs reproduce exactly from SHA/CRC-checked outputs.zip before and
after deletion with zero new compiler/KVM calls. Input/output bundles remain;
two RT roots remain,each below3GB. The largest inactive RT output archive,
prior live-delegation outputs.zip (4,775,160 bytes), was
also retired after33 exact core CSV readbacks. Its inputs.zip,analysis and
extract remain;complete prior raw-output replay is no longer available.
[Retirement](../../archive/experiments/rt-live/late-offer-20261019-01-data/retirement.csv).


After the scheduler/credential follow-up `5bc173cfa`,this run's pushed
outputs.zip(1,686,408 bytes) is retired after22 core
reader CSVs reproduce exactly. Its inputs.zip,analysis andextract remain;
older full-output replay statements describe the state before retirement.
[Receipt](../../archive/experiments/rt-live/scheduler-arrivals-20261019-01-data/retirement.csv).
