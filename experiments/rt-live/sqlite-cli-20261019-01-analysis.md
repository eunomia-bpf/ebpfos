# Packaged SQLite groups benefit from different live mmap policies

Two co-running process groups execute the unchanged Ubuntu SQLite3.45.1 CLI
against the same immutable database. The scan group selects the existing eager
mmap version; the indexed-lookup group selects the unchanged source version.
Across two independently loaded, probe-free KVM repetitions, this mixed choice
finishes **7.05% and7.35% sooner than the fastest declared uniform choice**.
All six paired bootstrap intervals are below parity. **New linked functions0;
one existing real entry, two compiled versions; per-call cost unmeasured.**
This establishes the bounded mapping-policy catalogue's usefulness for these
packaged application batches, not independent compiled mutable allocators or
full shared-state PoC6 acceptance.

Raw: `results/rt-sqlite-cli-20261019-01/`. The existing public cooperative owner
selects at each worker's idle boundary. Each process-group owner then forks and
executes the unmodified packaged CLI through the staged dynamic loader. Children
inherit the selected task view; the owner waits before selecting again. The
same `tools/rt.py run` command loads, checks and links the two source-derived
versions, transfers immutable capabilities, runs both groups and rolls back both
producer journal entries. There is no private loader, address configuration or
per-function routing code. The syscall route retains its existing task-table
load/indirect call; zero per-call overhead is not claimed.

| Probe-free repetition | Mixed median | Best uniform median | Reduction | Paired95% interval, mixed/uniform | Mixed wins |
|---|---:|---:|---:|---:|---:|
|1|39.106ms|42.071ms, unchanged|7.046%|0.9223–0.9363|31/32|
|2|39.141ms|42.247ms, unchanged|7.352%|0.9159–0.9432|29/32|

Native-only medians are42.414/42.723ms; eager-only medians195.450/197.286ms.
All five assignments, including reverse placement, use the same workload and
remain in the tables. Order rotates across32 blocks and CPU1/2 assignments
swap each block. The mixed/uniform-unchanged worst paired ratios are1.080× and
**7.068×**. The second repetition's worst mixed/native ratio is7.037×. These
outliers are retained, with no rerun, trimming or no-loss claim.
[Every contrast](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/comparisons.csv),
[all windows](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/pairs.csv),
[application tails](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/application-distributions.csv).

The fixed workloads preserve the previous catalogue's eight fresh-connection
full scans versus100 fresh-connection indexed lookups per batch. Here the real
CLI consumes generated SQL/.open commands in one subprocess per batch; it is
not the earlier purpose-built library client. The packaged binary is unchanged,
SHA256 `04d261a472c6838700310da6c8abaec05534945c6fe1a2b3353e945313fc20b4`.
Every query result and the exact end of CLI stdout are checked before waiting
for successful exit. The database contains16,384 rows/67,268,608 bytes. All
connections use read-only immutable `unix-none`: this is RAM-backed read traffic,
not SQLite writer locking, durability or device throughput. It differs from
WK's packaged-CLI global study, whose indexed batch uses one connection; these
results neither replace that study nor give a causal runtime comparison.
[Consumed files](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/inputs.csv).

Six KVM boots consist of one observed native/compiled pair plus two independent
probe-free native/compiled pairs. They pass **1,300 measured CLI batches,
70,200 checked queries,650 overlapping job pairs,192 compatibility checks and
12 exact native stdout/database-hash comparisons**. Warmups and library-based
compatibility probes are additional, unpriced work. Both process groups see the
same database inode. Existing mappings and connections remain usable after
version changes; invalid fd, unaligned offset and zero length retain native
errors. The final database hash is unchanged.
[Counts](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/acceptance.csv),
[objects](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/objects.csv),
[checks](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/checks.csv).

The observed pair records **742 compiled real mmap entries**:704 in eight CLI
descendants,20 in worker compatibility probes and18 in root setup. Both actual
versions execute in descendants of each worker, joined using the kernel parent
map and offered capabilities. Counts include dynamic-loader mappings and cannot
be equated with query count. Five controller calls outside the workload root
are excluded by the common reader. Observed timings receive no price credit;
priced plans contain no entry observer. Each of the three compiled runs freshly
passes the ordinary current-image load/entry checks and ends native with all
exec descendants drained. No new own-entry name or per-function differential
is inferred from aggregate application checks.
[Execution attribution](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/entry-attribution.csv),
[shared receipts](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/live/named-commands.csv).

Compatibility remains bounded. Representation/layout and input ABI stay the
same; both policies invoke the checked original Linux mapping primitive.
Linux retains synchronization, reference handling, callback and destruction
semantics. The checked alias/connection/error/hash observations exercise these
paths but do not prove their invariants under arbitrary interleaving. The
workers wait for their synchronous CLI children before switching; this does not
establish arbitrary-stack or asynchronous callback quiescence. Rollback changes
future code selection and preserves completed mappings; it does not undo their
effects. No layout migration or independent compiled stateful algorithm is
claimed. Eager MAP_POPULATE intentionally changes resource work and residency,
so equal query results do not establish resource equivalence.

Prices are complete paired application windows: fork/exec, loader/CLI parsing,
queries, stdout validation, waits, parent IPC and result export. SQL scripts are
prepared before timing. Cold source compilation, load, selection, warmup and
database hashing are excluded. This is neither per-call binding cost nor an
agent deployment/payback result. No new timing-only study is added.

The reused source versions and Linux7.1.8#6 image are the retained
[shared-interface SQLite inputs](sqlite-named-20261019-01-analysis.md), kernel
28f4a530b0/LLVM18.1.3, four CPUs,4GiB and TSC. The inherited verifier settings,
including2,048 subprograms versus upstream256, remain unchanged. No kernel,
verifier, compiler, KOperation or component body is changed here.28 host source,
provider and thread-attribution controls pass. Two setup attempts fail before
QEMU: the first omits the restored image, the second reuses its failed staging
directory. Both actual failures remain; the corrected fresh directory supplies
all six reported boots. The companion provider extractor initially expects a
verbose Linux banner in quiet serial logs; it is corrected to check the actual
KVM command/completion markers, without new guests.

Replay the recorded plan commands using the same shared entry point, then read
all actual outputs:

```sh
python3 tools/rt.py run --plan PLAN/plan.json --work FRESH_BUILD --out RUN --guest-jobs 1
python3 experiments/rt-live/sqlite-named/cli_analyze.py \
  --raw results/rt-sqlite-cli-20261019-01 \
  --out archive/experiments/rt-live/sqlite-cli-20261019-01-data
```

Each extracted CSV stays below1MB. Exact scoped inputs and raw results remain
until this analysis and its extracts are pushed; completed staging is then
retired while compressed replay inputs/outputs are retained.

After evidence reached origin/main, retired 379 regular files and1 own symlinks (278,089,824 logical bytes). CRC/SHA-checked `inputs.zip` and `outputs.zip` retain the exact scoped replay material; `archives.json.gz` records every member. All21 prior CSVs reproduce byte-for-byte from archived outputs after expanded-original removal, with0 new compiler/KVM calls. [Retirement/readback](../../archive/experiments/rt-live/sqlite-cli-20261019-01-data/retirement.csv). Two RT build roots remain, each below3GB.

For replay, restore the preceding SQLite inputs archive and this run's inputs.zip/outputs.zip at the repository root with `unzip` (preserving executable and symlink modes). Extra packaged-CLI shared libraries are captured under this run's `external-inputs/`; rebase those three plan file values to the captured copies when the host library bytes differ. Use a fresh build/output directory. The initial archive attempt follows a dangling packaged documentation symlink and fails before CLI deletion; the corrected archive preserves its link text. Original raw data is removed only after successful complete member readback.
