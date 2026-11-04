# Killed SQLite writer recovers across per-process view rollback

Raw: `results/rt-crash-cli-20261019-01/`. The shared runtime runs two packaged
SQLite process groups on one writable database under the existing original
and eager mmap versions. The accepted separate-native/compiled KVM pair passes
**210 worker checks,8 journal checks and8 lock-owner checks**. Each boot kills
one writer after observing uncommitted database bytes and a synchronized
rollback-journal header. The waiting writer recovers and commits; both groups
read counters `4,5,9`, the complete restored8MiB zero payload and `quick_check=ok`.
[Summary](../../archive/experiments/rt-live/crash-cli-20261019-01-data/summary.csv),
[journal observations](../../archive/experiments/rt-live/crash-cli-20261019-01-data/crashes.csv).

This extends the [orderly writable case](mutable-cli-20261019-01-analysis.md)
with process failure and hot-journal recovery. It exercises **one existing real
entry and two compiled policies; new names0**. The compiled boot records135
real mmap-entry calls:41 in the subsequently killed CLI,40 in the surviving
CLI,36 in the replacement CLI,and18 in the owners. The observer excludes five
producer calls outside the cooperative workload. Each child has its owner's
expected version and observed ancestry. These whole-lifetime counts include
the dynamic loader; they do not isolate recovery-phase mmap calls or price
the per-call path. [Attribution](../../archive/experiments/rt-live/crash-cli-20261019-01-data/entry-attribution.csv).

After the original four held-writer/SQL-abort rounds,group0's CLI begins a new
transaction,adds1000 to its own/shared counters and replaces the8MiB payload
with random bytes. `cache_size=10` forces page spilling. The workload requires
the journal's actual eight-byte magic and size greater than8192,and requires
a changed database overflow page at offset4MiB. Group1 is observed retrying
in syscall230 while its write transaction waits. Both owners then try the
other offered code view,map the existing inode and restore their previous
view before the held writer is killed. There are10 actual compiled owner
trial rollbacks across the complete workload.

The owner sends SIGKILL to its CLI and reaps the expected signal status.
The waiting CLI completes its transaction after native SQLite recovery.
Group0 starts a replacement packaged CLI,which inherits version1 from its
owner; the original surviving group1 CLI retains version2. Both clients
compare all payload bytes against `zeroblob(length(v))`,check the committed
counters and database structure,and both retained mappings match pread of
the same inode. The rollback journal disappears. Finally the owners select
native and close their managers while both clients remain alive. Both still
query sum18,then all children,mappings and fds drain and the write lock is free.
Across the accepted pair there are18 commits,16 explicit SQL aborts and two
killed uncommitted transactions. [Worker checks](../../archive/experiments/rt-live/crash-cli-20261019-01-data/checks.csv),
[pending syscalls](../../archive/experiments/rt-live/crash-cli-20261019-01-data/waits.csv),
[object identities](../../archive/experiments/rt-live/crash-cli-20261019-01-data/objects.csv).

All declared stdout and table-column differentials match the separate native
boot. The native arm uses the same L1-enabled image without target programs;
it is not an upstream-stock kernel build. The image SHA is
`667a9d976698b1eb19af897e2d369a3c9451c6719552f4c0ebc98f074629844d`.
Both source-derived component objects and their prior KVM admission receipts
are restored byte-for-byte from the pushed writable case,and the named service
rechecks each on the current image before linking. No fresh source compilation
or source-admission boot is claimed here. Both producer replacement journals
restore successfully after complete descendant drain.
[Inputs](../../archive/experiments/rt-live/crash-cli-20261019-01-data/inputs.csv),
[shared live receipts](../../archive/experiments/rt-live/crash-cli-20261019-01-data/live/named-commands.csv).

Six KVM boots occur. The first two pairs stop at an observation failure before
SIGKILL: the chosen table-root page remains unchanged even though the journal
header is valid and has8,704,568 bytes. The second pair separates those facts
in its diagnostic rows. Sampling the overflow payload page resolves the
observation; the final pair passes. Those four failed boots get no recovery
credit. Two earlier host setup failures launch no guest: a missing libbpf
include path,and reuse of a partial guest filesystem. The retained build
command restores the existing headers/library and a fresh work directory.
[Attempts](../../archive/experiments/rt-live/crash-cli-20261019-01-data/attempts.csv).

The plan generator adds only command data for `tools/rt.py run --guest-jobs 2`.
The C application uses the public cooperative API; no private loader,switch
runner,per-function routing,verifier change or per-call instruction is added.
See the [documented command](../../archive/experiments/rt-live/sqlite-named/README.md) and extract with:

```sh
python3 experiments/rt-live/sqlite-named/crash_analyze.py \
  --raw results/rt-crash-cli-20261019-01 \
  --out archive/experiments/rt-live/crash-cli-20261019-01-data
```

The [compatibility table](../../archive/experiments/rt-live/crash-cli-20261019-01-data/compatibility.csv) keeps
the acceptance limits explicit. Linux and SQLite still implement the mutable
allocation,locking,writing and recovery algorithms. The compiled variants are
mmap policies. SQLite's hot-journal recovery inverts its own transaction;
the runtime's code-view rollback does not undo completed kernel effects.
This is process failure in a running guest,not a power-loss/durable-storage
test. Independent compiled mutable algorithms,generic joint state/effect
rollback,migration,queued compiled callbacks,held compiled kernel frames and
physical code reclamation remain unaccepted. Per-call median/tail and benefit
are unmeasured here; the prior immutable7.05%/7.35% policy result remains
separate,including its recorded losing tails. Whole-image headline gain0.

Completed owned builds and expanded raw outputs retire after this analysis
and its CSVs are pushed; exact runtime inputs and all attempts are retained
in the raw archive.

After evidence commit `ab21ff11d` reached origin/main,retired290 owned regular
files,zero symlinks and58,748,765 logical bytes from the completed build and
expanded raw tree. Logical bytes are not a net physical disk saving claim.
`inputs.zip` keeps exact executable inputs,component objects/catalogues,plan,
database and the failed-attempt binaries; `outputs.zip` keeps all six guest
outputs,host setup records,build commands and source snapshots.
`archives.json.gz` records member SHA/length/type;CRC and every member are
checked. All21 core CSVs replay byte-exact both before and after retirement,
with zero compiler/KVM calls. The adjacent retirement CSV is additional.
The two retained RT build roots remain763MiB and about1.2GiB;this step's
nested build is gone. [Retirement](../../archive/experiments/rt-live/crash-cli-20261019-01-data/retirement.csv).

Restore runtime inputs with `unzip results/rt-crash-cli-20261019-01/inputs.zip`
from the repository root;it preserves executable and symlink modes. Use a
fresh `--work` directory when replaying the archived plan. For offline evidence
extraction,unpack `outputs.zip` into a temporary directory and pass its
`results/rt-crash-cli-20261019-01` to the analyzer. The inherited image uses
previously disclosed unchanged verifier settings,including the2,048-subprogram
cap versus upstream256. Its refreshed L1 objects are pinned at28f4a530b0;the
native base comes from retained configured source as recorded in the prior
writable analysis. Neither the image nor these bounded checks becomes a new
stock-kernel or full-source closure claim.
