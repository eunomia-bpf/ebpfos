# Execute the newly admitted original group comparator

Raw: `results/rt-groups-writers-20261019-01/`. The preceding
[credential-constructor cut](cooperative-recovery-20261019-01-analysis.md)
leaves one admitted original body, gid_cmp. It now links through the common
named interface and executes **136,300 times at its actual Linux entry** while
ordinary setgroups calls construct/sort/publish credentials. There is no test
entry calling the comparator. **New linked names0; new witnessed names1**:
the frozen canonical ledger already links gid_cmp but has no observed entry
witness for it. This does not replace the credential constructor or close
mutable-writer PoC6.
[Real entry/calls](../../archive/experiments/rt-live/groups-writers-20261019-01-data/live/functions.csv),
[frozen ledger membership](../../archive/experiments/rt-live/groups-writers-20261019-01-data/headline.csv).

The source command resumes its prepared seven-name cut with `--from-phase run`,
which delegates to the same `tools/rt.py batch --interface named` service.
The actual current-image load and cold entry checks apply normally. Other
names keep their recorded source, assembly, binding and verifier refusals;
only the comparator publishes. The global journal runs **1→0→1→0** with five
matching entry-word observations and two decoded direct targets. Its original
entry prefix restores. This is global selection, not a per-process helper route.
[Commands and refusals](../../archive/experiments/rt-live/groups-writers-20261019-01-data/live/named-outcomes.csv),
[byte readback](../../archive/experiments/rt-live/groups-writers-20261019-01-data/live/entry-bytes.csv).

The separate native boot runs one workload window; the compiled boot runs five
windows, two with the comparator selected. All six outputs match exactly. Each
window makes32 real setgroups updates with257 permuted IDs, validates all8,224
sorted IDs and obtains32 successful replies from a forked child retaining its
original three-ID credentials. It then runs unchanged BusyBox `id -G` and
checks the full257-ID vector plus primary GID0. Across the six windows that is
**192 updates, 192 retained-credential checks and49,344 sorted-ID checks**.
These are bounded whole-workload/state observations, not a separate exhaustive
function differential. Fork/COW references retain the old graph; no kernel
object-address identity observation is claimed in this follow-up.
[All windows](../../archive/experiments/rt-live/groups-writers-20261019-01-data/workload-checks.csv).

The compiled comparator reads its two original arguments and returns ordering;
it does not write the mutable credential graph. Native Linux still allocates,
sorts around that callback, validates namespaces and publishes credentials.
The assembly user-read obligation, absent refcount source/binding and sort
pointer-bounds rejection remain the actual constructor barriers. Native checks
and rollback do not establish independent compiled mutable algorithms, general
shared-state compatibility, layout migration, effect undo or a usefulness win.

Execution uses the retained image72 and frozen source/compiler identities in
the source command receipts, Linux7.1.8#6/Clang18.1.3, four CPUs,4GiB and TSC.
Its inherited verifier settings are unchanged, including the previously
disclosed2,048-subprogram cap versus upstream256. No kernel, verifier, JIT,
KOperation or compiler patch is introduced by this follow-up. All source
admission failures remain in the predecessor table. The fixture's first host
build missed `<grp.h>` and failed before a guest; the corrected build passes.
No per-call timing study is run; median/tail and binding cost are unmeasured.

Replay the recorded `link-command.json.gz` with the common source command after
restoring archived inputs, then extract:

```sh
python3 experiments/rt-live/groups-writers/analyze.py \
  --raw results/rt-groups-writers-20261019-01 \
  --out archive/experiments/rt-live/groups-writers-20261019-01-data
```

This step runs two additional KVM boots. The seven predecessor source-check
boots and two SQLite recovery boots are separate and are not counted again.
CSV key data is below1MB; raw output stays until analysis and extracts are pushed.

After both evidence commits are pushed, the combined retirement removes this
step’s expanded build/raw files while retaining CRC/SHA-checked inputs.zip and
outputs.zip. Restore them from the repository root for replay; borrowed frozen
SDK/image inputs remain unchanged. All12 callback extract tables replay
byte-for-byte after expanded-original retirement, without compiler/KVM calls.
[Combined retirement/readback](../../archive/experiments/rt-live/cooperative-recovery-20261019-01-data/retirement.csv).

On subsequent copied-transfer lease repair `80ba5c027`, this run's pushed
outputs.zip (2,136,733 bytes), the largest inactive RT
output archive, was retired after 12 core CSVs reproduced byte-for-byte. The
analysis,extract and inputs.zip remain; earlier full-output replay statements
describe the pre-retirement state. See the later
[retirement receipt](../../archive/experiments/rt-live/transfer-alias-20261019-01-data/retirement.csv).
