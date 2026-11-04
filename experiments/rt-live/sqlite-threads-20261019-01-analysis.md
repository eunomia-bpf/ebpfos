# Threaded clients through the shared task runtime

The common task report now credits actual worker-thread calls through their
kernel-observed process identity. Two scoped KVM boots complete 1,080 SQLite
requests, 64 mapping/lifetime checks and four exact native/compiled stdout/hash
comparisons. The report retains **452 worker-thread compiled calls plus 18 setup
calls**, rather than silently crediting only the latter. Both producer journals
restore native after the workload drains. **New linked names 0; per-call cost
unmeasured; full stateful PoCs 5/6 remain unaccepted.**

Raw: `results/rt-sqlite-threads-20261019-01/`. The same shared `tools/rt.py run`
and `report-task` interface loads, links, executes and rolls back both existing
mmap versions. This is not a whole-image batch. The original/eager component
graphs, native image, SQLite library and database are recovered byte-for-byte
from the previous pushed replay bundle. No new source admission is claimed;
the named service performs their ordinary current-image loads and entry checks
again. [Inputs](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/inputs.csv),
[commands and replies](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/live/named-commands.csv).

## The real reporting failure and generic repair

The existing removable observer already records `pid_tgid` per entry and
TGID-keyed parent edges. The common reader instead tried to follow ancestry
from the lower TID and required `TID == TGID`. With the real threaded run,
`report-task` succeeded but discarded every SQLite worker counter as unrelated.
It reported 18 setup calls. Its complete output and compact pre-repair tables
are retained; these are actual readbacks, not fabricated fixture failures.
[Before counts](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/before-functions.csv),
[discarded threads](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/before-excluded.csv).

The shared collector and checked-table reader now resolve the kernel-observed
TGID to the session's actual exec receipt and optional cooperative ancestry.
They preserve each TID counter and the existing offered-version checks.
Missing/conflicting parents, cycles, unrelated thread groups, session confusion
and unoffered versions remain refusals. No observer/kernel, verifier, budget,
KOperation or component-call routing operation changes. The same completed KVM
pair reads back as 470 calls. Six new real-table regression controls and the
existing ancestry/session/capability controls run 50 tests: **49 pass, one
existing manager-layout control skips because its historical build was retired**.
These are host readbacks and transport controls, not additional KVM boots.
[Correct counts](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/live/task-counts.csv).

## Actual thread selection and shared-state obligations

Two forked process-group leaders each create one pthread. The new thread opens
its own cooperative owner, executes all SQLite work, changes views at idle
batch boundaries and acknowledges native selection before exiting. Its leader
never selects a compiled view. The default single-thread client mode remains
available; `plan.py --worker-threads` only supplies command data to the shared
runner. There is no private loader or hand-written function-address setup.

Five assignments retain native/native, unchanged/unchanged, eager/eager and
both mixed directions. Every pair overlaps in both boots: ten positive
overlap windows. Scan and lookup request counts, results and checksums match
the separate native boot. Both groups share one immutable read-only database
inode. Within each group, the leader and selected worker share their actual
address space and descriptor table. While the worker's selection is active,
its leader checks eight native mmap/munmap calls at each of five boundaries:
80 calls per boot, 160 total. **No leader TID has a compiled entry hit.**
The actual 452 worker hits split 21/21 between scan versions and 205/205 between
lookup versions, including five diagnostic mappings per worker/version.
The other 432 hits are ordinary SQLite request mappings. Counts are aggregate
per worker/version; no per-cell execution attribution is inferred.
[Tasks and requests](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/applications.csv),
[native sibling controls](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/leaders.csv),
[worker counts](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/worker-counts.csv).

Representation is unchanged. Both compiled wrappers reuse the existing typed
native mapping boundary and add no direct mutable kernel-field algorithm.
Linux retains mapping locks, ownership/reference rules, faults and native
in-flight behavior. Nonzero offsets, invalid offsets/fds, zero length and live
aliases/connections across selection changes pass; before/after database hashes
stay equal. Calls/helpers are synchronous and each selecting thread changes
only at its own idle boundary. Thread join and the named exec receipt drain the
work before producer rollback. The test does not reclaim arbitrary suspended
kernel stacks or asynchronous callbacks. Layout migration and joint undo of
completed mapping effects are not exercised.
[Checks](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/checks.csv),
[shared inode](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/objects.csv),
[drain/rollback readback](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/live/readback.csv).

This establishes calling-task selection, including native siblings sharing the
same mm. It does not establish a process-wide atomic switch of all threads or
two independent compiled stateful algorithms. Native and compiled workload
outputs agree; intentional eager population can still change resource work.
All intervals are observer-attached diagnostics, retained with `price_credit`
false. There is no new timing study or speedup claim; the preceding probe-free
SQLite catalogue result remains a separate experiment.

## Reproduction and identity

Build the client with the recorded `application-build.json` command; the only
application change is the optional pthread/native-sibling mode and TID output.
The inherited image is Linux 7.1.8#6 at kernel 28f4a530b0, Clang/LLVM 18.1.3,
four vCPUs and 4 GiB RAM; the unchanged TSC clock is checked in both guests.
The separate native arm uses the same L1-capable image with no target graphs,
not a separately built stock kernel. The inherited 2,048-subprogram cap differs
from upstream's 256; no verifier limit is changed here. The shared checkout's
kernel pin is not modified by this run. Exact bytes and loaded candidates are
retained, including the input image SHA in the CSV.

```sh
unzip results/rt-sqlite-named-20261019-01/inputs.zip -d .
unzip results/rt-sqlite-threads-20261019-01/inputs.zip -d .
unzip results/rt-sqlite-threads-20261019-01/outputs.zip -d .
python3 tools/rt.py run --plan .build/rt-distinct-components-image-20261018-01/sqlite-threads/plan/plan.json \
  --work .build/rt-distinct-components-image-20261018-01/sqlite-threads/replay \
  --out results/rt-sqlite-threads-replay --guest-jobs 1
python3 experiments/rt-live/sqlite-named/thread_analyze.py \
  --raw results/rt-sqlite-threads-20261019-01 \
  --out archive/experiments/rt-live/sqlite-threads-20261019-01-data
```

The prior compact replay ZIP supplies unchanged source/image inputs; this run's
plan and application are retained separately. Committed CSVs are all below1MB.
No raw input/output is removed before its corresponding analysis and extract
have reached origin/main.

After `7cca1465d` reached origin/main, CRC/SHA-checked replay ZIPs retain the
exact raw evidence and new client/plan. Retire **231 owned expanded files /
162,740,597 logical bytes**, including the restored predecessor inputs and
two runtime-generated publication-contract logs. The initial empty-directory
cleanup correctly refuses those two retained logs; archive and verify them
before removing their directories. A replay after expanded-original retirement
reproduces all **20 guest-data CSVs byte-for-byte**, with zero compiler or KVM
calls. Two additional CSVs retain host-control and retirement counts. Both RT
build roots remain below3GiB (763MiB and1.2GiB), with no threaded-run tree left.
[Retirement/readback](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/retirement.csv),
[host controls](../../archive/experiments/rt-live/sqlite-threads-20261019-01-data/host-controls.csv).
