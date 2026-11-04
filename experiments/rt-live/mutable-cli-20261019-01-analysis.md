# Packaged SQLite writers keep shared state through per-process view rollback

Raw: `results/rt-mutable-cli-20261019-01/`. Two process-group owners run
unchanged packaged SQLite CLI children under different compiled mmap versions,
against one writable8,409,088-byte database inode. SQLite uses its normal unix
VFS and rollback journal. In the final separate-native/compiled KVM pair,
**172 worker checks and8 lock-owner checks pass**, including16 commits and16
aborted transactions across the two boots. The compiled guest records94 actual
mmap entry calls:39 in each CLI child and16 in the owners. Both selected child
versions are witnessed; both producer journals restore after complete drain.
[Summary](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/summary.csv),
[actual attribution](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/entry-attribution.csv).

This extends the existing policy demonstration to live mutable file state.
It remains a bounded compatibility check of demand/eager mapping policies;
Linux and SQLite retain their native allocation,locking and write algorithms.
It does not establish independent compiled mutable algorithms or full PoCs5/6.
One existing real entry/two versions run here; **new entry names0**. The prior
immutable-workload7.05%/7.35% median benefit remains a separate result with its
recorded losing tails. This workload receives no new benefit or per-call price
credit. Median/tail remain unmeasured; no timing study is added.

Each group first selects its offered view and starts a packaged CLI using the
same inherited kernel task selection. Both owners retain an fd and two shared
read-only mappings of the database. Four rounds alternate the holding writer.
That CLI begins an immediate transaction and updates its own counter plus a
shared total, then waits for more input while retaining its reserved-byte
write lock. The other CLI attempts a transaction and is observed in an actual
clock_nanosleep syscall while retrying. F_GETLK identifies the held lock's
owner as the expected CLI PID. Both owners then begin the other offered view,
map the existing inode and roll back their trials **before releasing the held
writer**. The independently selected child versions remain unchanged.
[Locks](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/locks.csv),
[pending syscalls](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/waits.csv).

The holding writer commits and the pending writer completes. Both children
then perform a second update that SQL explicitly rolls back. After every
round, both clients see counters r,r,2r and SQLite quick_check returns ok.
Both retained mappings match pread of the same inode after those commits.
Finally both owners select native and close their cooperative managers while
the CLI children remain alive. Both children still query the committed sum16,
then exit successfully; all mappings/fds drain and the reserved lock is free.
Each group has43 checks per boot. All declared native/compiled table columns
and stdout match. These are bounded aggregate state comparisons, not individual
mmap return/state differentials or storage-device durability measurements.
[Checks](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/checks.csv),
[same-inode identities](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/objects.csv),
[shared receipts](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/live/named-commands.csv).

The [compatibility obligations](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/compatibility.csv)
separate what is checked from what remains open. Layouts and native lock
algorithms remain unchanged. The live objects are real file descriptors,VMAs,
one inode and its page cache, rather than copied stand-ins. Synchronous native
helpers retain their original contracts. The held transaction and retrying
application are in flight; no compiled mmap kernel frame is deliberately
suspended. Producer journals retain graph references, so physical code
reclamation is not demonstrated. SQL performs its own transaction undo;
restoring a code view does not invert completed mappings or supply a generic
joint state/effect rollback. Migration and queued compiled callbacks remain
outside this check.

The public `tools/rt.py source` and `tools/rt.py run` pipeline supplies all
compilation,verification,linking,selection,rollback and separate-native checks.
The new plan contains command/file data only. Shared CLI fork/exec/pipe helpers
are factored into cli_process.h and reused by both workloads. The existing
application's complete optimized LLVM IR compares byte for byte before/after
that refactor, excluding its source filename/ModuleID. No framework call-path
instruction,verifier rule,budget or KOperation changes. Names in the plan come
from its two checked catalogues; there is no new per-function runtime handling.

The first pair failed at the prerequisite: the older retained image disables
FILE_LOCKING, so normal SQLite VFS reads fail with database-is-locked errors.
Both versions had linked, but that failed application gets no compatibility
credit. A fresh native base changes exactly CONFIG_FILE_LOCKING from n to y
([configuration extract](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/configuration.csv)).
That is a boot-time configuration change,not a live data-layout transition.
The common image builder refreshes its substrate at kernel28f4a530b0 and exports
the existing checked six-argument mmap helper. An initial native-only control
then fails its wchan-symbol observation in both boots, after some real
transactions complete. Capturing the actual pending sleep syscall replaces
that unreliable observation; a second native-only pair passes. Neither pair
claims compiled selection or performance credit.

Old retained terminal IR also correctly refuses image-linking with
`instruction disagrees with source binding`: its IDs belong to the earlier
image. Those checks stay intact. Both variants are freshly compiled from
original/configured C and the previously authored eager policy against the
new image; both independently admit in KVM and emit. They are reverified again
by the live named service before selection. One source admission is the
canonical original,one is the policy variant, not two new WK original names.
[Source admissions](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/source-admissions.csv).

Ten KVM boots occur:two failed prerequisite,two failed wait observations,two
successful native-only controls,two fresh source checks,and the final two-boot
pair. All attempts remain in [the table](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/attempts.csv)
and raw receipts. The final pair uses the same L1-enabled Linux7.1.8#1 image,
Clang/LLD18.1.3,four CPUs,4GiB and TSC. Native is a separate boot without target
programs,not a new upstream-stock build. The substrate pin names the refreshed
L1/header objects; the native base comes from the retained configured source.
Inherited verifier settings,including the previously disclosed2,048-subprogram
cap versus upstream256,remain unchanged. The packaged CLI bytes match the prior
case; executed image/controller/manager/component identities are captured before
the final launch. [Inputs](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/inputs.csv).

Use the documented [command-data generator](../../archive/experiments/rt-live/sqlite-named/README.md) and common
runner. Extract all evidence with:

```sh
python3 experiments/rt-live/sqlite-named/mutable_analyze.py \
  --raw results/rt-mutable-cli-20261019-01 \
  --out archive/experiments/rt-live/mutable-cli-20261019-01-data
```

Completed owned builds/raw outputs retire only after this analysis and CSVs
reach origin/main. Exact runtime inputs,configuration/command records and
compressed outputs remain for replay; borrowed SDK/source trees stay intact.

After c640bef31 and dc6d1a5a5 reached origin/main, retired17,945 regular files/1,548,418,923 logical bytes and62 own symlinks. All22 evidence CSVs reproduce byte for byte from the CRC/SHA-checked output archive after expanded-original removal,with0 new compiler/KVM calls. inputs.zip retains the executed kernels,component/controller/CLI bytes,source snapshots and configuration/command inputs;5,279 rebuildable native build files are discarded instead of archived. The native base can be rebuilt from the retained configured source and captured commands/configuration. Both RT roots remain below3GB;borrowed SDK/source trees and prior result archives are unchanged. [Retirement/readback](../../archive/experiments/rt-live/mutable-cli-20261019-01-data/retirement.csv).

Restore outputs.zip at the repository root before offline extraction. Restore inputs.zip with unzip,which preserves executable/symlink modes,for a fresh runtime replay;use a new work/output directory with the captured final plan. Rebuilding an image requires rebuilding its native base,not relinking the discarded thin-archive members.

The completed outputs.zip was retired after its analysis/CSVs were pushed,
during the [two-export component cleanup](memory-component-20261019-01-analysis.md).
Committed tables and the input archive remain;complete historical output replay
is no longer retained. This changes no prior execution or measured result.
