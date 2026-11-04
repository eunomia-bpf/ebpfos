# Failed owner preparation remains retryable before two SQLite groups run

Raw: `results/rt-owner-open-20261019-01/`. The public
`rt_cooperative_open` now prepares into temporary state, validates the whole
handoff and manager before publishing the owner, and releases temporary
allocations on failure. Borrowed handoff descriptors remain open; their
original flags are retained/restored. Aliased slots are captured before any
flag mutation. Success keeps the existing ownership/CLOEXEC behavior and native
initial selection. Ordinary component calls receive no added instructions.
[Public API](../../runtime/link/include/cooperative_views.h).

The actual pre-fix C executable reproduces **11 failed checks out of16**: a
trailing empty slot leaves allocated state and changes an inherited fd's flags;
subsequent opens return EBUSY instead of their specific preparation errors.
This is host evidence of the setup bug,not a pre-fix kernel execution result.
The corrected public API returns the actual EINVAL,ENOENT and EPROTOTYPE errors,
leaves the caller's zero record reusable and preserves real fd counts/flags.
[Before](../../archive/experiments/rt-live/owner-open-20261019-01-data/open-before-host.csv),
[KVM checks](../../archive/experiments/rt-live/owner-open-20261019-01-data/open-retry.csv).

One separate native/compiled KVM pair runs the same four failed-open cases
before **each of two process-group owners** starts its application: malformed
slot list,malformed channel tuple,missing manager and real wrong-layout manager
ELF. All64 checks pass and match native exactly. The two compiled owners then
open the actual manager successfully,select the original/eager source-derived
mmap versions independently,and fork/exec the unchanged packaged SQLite CLI.
Both mixed assignments execute,and all five application windows overlap.
The shared `tools/rt.py run` interface freshly checks both candidates on the
current image and drains exec descendants before rolling back both producer
journals to native. No extra loader or function-specific route is introduced.
[Commands and rollbacks](../../archive/experiments/rt-live/owner-open-20261019-01-data/live/named-commands.csv).

The pair checks **20 CLI batches,1,080 SQL queries,64 mapping/error/alias
compatibility checks and4 exact stdout/database-hash comparisons**. Both groups
read the same actual immutable database inode. The common observer records
**742 compiled real-entry calls**,704 in CLI descendants;five controller calls
outside the workload root are excluded. Both actual resident versions execute
in descendants of both owners. Existing mappings/connections remain usable and
the database hash is unchanged. These are bounded observations,not proofs of
arbitrary interleaving,asynchronous callback quiescence or layout migration.
[Application results](../../archive/experiments/rt-live/owner-open-20261019-01-data/applications.csv),
[attribution](../../archive/experiments/rt-live/owner-open-20261019-01-data/entry-attribution.csv),
[counts](../../archive/experiments/rt-live/owner-open-20261019-01-data/acceptance.csv).

This is a functional observation with an attached observer,not another timing
study. The existing extractor's `measured_CLI_batches` field counts20 checked
batches here;`priced_windows=false` and every summary row has price_credit=false.
**New linked names0;one existing entry/two versions;per-call median/tail
unmeasured.** The earlier immutable application benefit7.05%/7.35% and its
losing tails remain [separate evidence](sqlite-cli-20261019-01-analysis.md).
They are not remeasured or attributed to this cold setup repair.

The versions retain the source wrapper's layout/ABI and invoke the original
checked Linux mmap primitive. Linux still owns synchronization,allocation,
references and shared-state writers. This repair protects cold descriptor
ownership;it does not supply two independent compiled mutable algorithms or
complete full PoC6. The credential writer's loaded-pointer lifetime/write
obligation remains the [actual blocker](credential-provider-20261019-01-analysis.md).
Code rollback changes future selection;it does not invert completed mappings.
Native bootstrap setup is not an admitted eBPF runtime body.

The run restores exact source-derived candidate objects and Linux7.1.8#6 image
SHA256 `667a9d976698b1eb19af897e2d369a3c9451c6719552f4c0ebc98f074629844d`
from the pushed mutable-CLI input archive;the immutable database comes from
the pushed packaged-CLI archive. Native Linux runs separately on that same
L1-enabled image without target replacement,not a newly built upstream-stock
kernel. No compiler,verifier,budget,kernel or KOperation changes occur. The
inherited2,048-subprogram cap versus upstream256 is unchanged. Prepared objects
are reused;actual load/publication checks run again in this KVM pair.

The actual C API/retirement host controls pass. The broader cooperative
recovery/transfer/retirement/open suite runs28 methods:27 pass,one old manager
layout fixture skips because its historical manager was retired. The first
new host fixture uses a global named `license` in the same-named ELF section
and fails before any BPF load;renaming it `_license` fixes that assembly naming
collision. That initial failure is retained as `host-first-failure.json.gz`.
No execution credit is assigned to it.

Generate command data with the existing SQLite plan helper,adding
`--open-retry --sqlite-cli SQLITE3 --blocks 1 --observer OBSERVER.o`;use the
same `tools/rt.py run --plan PLAN --work FRESH_BUILD --out RUN --guest-jobs 2`.
Recorded commands and input hashes are retained in raw. Extract all21 small
CSV tables with:

```sh
python3 experiments/rt-live/sqlite-named/cli_analyze.py \
  --raw results/rt-owner-open-20261019-01 \
  --out archive/experiments/rt-live/owner-open-20261019-01-data --observed-only
```

Landed repair and KVM evidence: `6cbcd4d8a`. After it reached origin/main,
retired131 own regular files,89,104,007 logical bytes,no symlinks. This removes
the completed nested build and expanded run receipts;it is not a net disk-space
claim. Both remaining RT roots are below3GB. Borrowed SDK/libbpf/compiler inputs
are untouched. [Retirement](../../archive/experiments/rt-live/owner-open-20261019-01-data/retirement.csv).

`inputs.zip` retains this step's exact configured image,candidates,managers,
client,database and plan;`outputs.zip` retains the raw receipts,source snapshots
and original failed host control. All archive CRCs and manifest member SHA256s
pass. All21 core CSVs reproduce byte for byte from extracted outputs before
and after retirement,with zero additional compiler or KVM calls. The manifest
and counts remain as `archives.json.gz` and `retirement.json.gz`. For offline
readback,extract outputs.zip into a temporary repository-shaped directory and
point the command above at its extracted raw run. For a fresh KVM replay,
restore inputs at their archived repository-relative paths and restore Unix
executable modes from ZIP attributes;the existing repository tools and retained
SDK/libbpf are required to rebuild changed clients.
