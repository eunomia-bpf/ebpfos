# Real TTY entries under BusyBox terminal control

A scoped KVM follow-up to [Batch37](image-intake-analysis.md) links15 TTY
originals together and observes **335 compiled calls through four real Linux
entries**: tty_lock67,tty_lock_interruptible67,tty_unlock134 and
tty_unlock_slave67. These use the kernel's ordinary BusyBox callers and the
same frozen original objects as the larger cohort. They receive execution
credit here;the generic Batch37 workload alone supplies no observed new calls.
The 15 names are already in Batch37's2,517 joint cohort,so this adds zero new
names and does not put both experiments in one residency interval.
[Functions](../../archive/experiments/rt-live/tty-data/functions.csv), [executed entries](../../archive/experiments/rt-live/tty-data/executed.csv),
[raw counters](../../archive/experiments/rt-live/tty-data/sampled-entry-counts.csv).

Separate native,compiled and forced-rollback boots pass. Both switched arms
restore all15 entries through one journal;all150 target-byte checks match.
The known tty_unthrottle load refusal remains EACCES at the missing eight-byte
bitmap authority;it is neither executed nor given link credit. Complete native,
compiled and forced workload blocks are2/62/37,with two final active-cohort
blocks in the normal arm. Every complete body equals native. Each block performs
four BusyBox stty save/idempotent9600/restore cycles on /dev/ttyS0,console writes,
and384 checked scheduler yields. Thus8/248/148 full cycles restore the captured
termios strings. The forced129-byte partial tail is excluded. Controller-owned
workload ECHILD precedes restoration/program release in every arm.
[Arms](../../archive/experiments/rt-live/tty-data/arms.csv), [workload](../../archive/experiments/rt-live/tty-data/workload.csv),
[cycles](../../archive/experiments/rt-live/tty-data/cycles.csv), [drain](../../archive/experiments/rt-live/tty-data/workload-retirement.csv),
[journal](../../archive/experiments/rt-live/tty-data/journals.csv), [bytes](../../archive/experiments/rt-live/tty-data/entry-bytes.csv).

The first native workload attempted changes through /dev/console and exited1:
BusyBox reported it could not perform all requested operations. No compiled
selection or execution occurred. A same-image native diagnostic shows successful
save/readback and idempotent9600 on /dev/ttyS0;the revised workload is bounded
to those supported operations,not a successful arbitrary baud-transition claim.
The diagnostic left shell xtrace enabled across export,so the default serial
reader failed. Anchoring the actual framing lines and excluding exactly four
retained xtrace lines recovers a base64-valid,gzip-CRC-valid tar. Original serial,
all four exclusions,decoded diagnostic and reader are archived. Only this native
diagnostic uses recovered transport;all three final boots decode unchanged.
The initial failed workload/source/plan/controller and full raw output remain
separate. [Attempt dispositions](../../archive/experiments/rt-live/tty-data/native-attempts.csv),
[exact replay](../../archive/experiments/rt-live/tty-data/archives.csv).

All15 callable targets have counter observations;the other11 record zero calls.
No timing or scalar comparison is collected. The four entered roots have
whole-workload equality,not a per-function shared-state semantic proof or a
per-call median/tail cost. Removable observers affect these counted runs and
are distinct from direct entry binding. Static JIT/native/caller dumps belong
to the separately loaded Batch37 copies;they are not measurements of these
copies' latency. Both boots use the same L1-enabled Linux7.1.8 image;native is a
separate boot,not a separately built stock kernel. [Images](../../archive/experiments/rt-live/tty-data/images.csv),
[cost cells](../../archive/experiments/rt-live/tty-data/sampled-costs.csv), [differential cells](../../archive/experiments/rt-live/tty-data/sampled-differentials.csv).

This adds a component workload,not function-specific linking configuration.
No compiler/kernel/verifier/JIT/budget/hot-path/KOperation change occurs.
It establishes neither per-process TTY policy versions nor general PoCs5/6;
their earlier closed,unaccepted status stays. Per-process effect composition
and usefulness retain their own [separate evidence](policy-conflict/effects-analysis.md).
No whole-image compiler/admission batch ran and no workstream was awaited.

Raw:`results/rt-tty-callers-20261018-01/`,final arms at
`{native,compiled,failure}/`,failed native at`native-failed/`,diagnostic at`probe/`.
`inputs.zip` retains exact frozen runner/source closure,objects,authority,IR,
workload and actual controllers/managers;`outputs.zip` retains final and failed
raw receipts,commands and original diagnostic serial. Canonical source images
remain at`results/rt-cpu-arrivals-20261017-01/execution-image/`.
Expanded duplicates retire only after this evidence is pushed.

After `7ec811a5d` was pushed,[retirement](../../archive/experiments/rt-live/tty-data/retirement.csv) removed 501 completed raw/build files/49,012,736 allocated bytes across7 owned paths. Inventory was saved before deletion;no live reader or foreign path was removed. All45 canonical object/authority/IR references and53 retained paths remain hash-identical;both replay ZIPs pass CRC. Raw directory citations above are historical;replay archives,canonical inputs and two RT build roots remain.
