# Original timestamp writes join eight BusyBox components

**Seventeen original Linux entries now run in eight replaceable groups.**
The new entry, `set_normalized_timespec64`, executes through real filesystem
and timekeeping callers. Separate native and compiled KVM guests pass eight
held-call switches, 48 exact file timestamp cases and the clock/error checks.
Both compiled versions execute normal input, signed borrow and positive carry
with zero bad output-field checks. This adds one original BusyBox-path function:
seventeen of 1,012, about **1.68%**; the 80% goal remains distant.

The [report scopes](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/checks-summary.csv) contain **95 timestamp
checks**, **75 preceding lifetime-report checks**, **424 inherited current
checks** and **422 fresh preceding checks**. The inherited extractor checks
all verifier logs, so the current count includes the two new admitted roots.
These report counts overlap and are not a count of independent proofs.

## Source, fields and actual loading

WK's completed open-boundary `20261014T200028Z` admits the
[selected original](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/wk-selection.csv). The later completed
`20261014T221552Z`, published during this step, still admits its body and closure.
It has a retained
three-argument, void native entry and writes a sixteen-byte timestamp through
its output pointer. It has no source native dependency or registration. This
makes it a small state-writing component reached by existing Linux callers.
Pointer/aggregate-return alternatives need stronger entry contracts; this
step retains the L1 substrate's existing scalar/void result contract.

The runner extracts the unmodified function from the matching image's
`/var/tmp/sc-native-inline-cr4-20261012/image/kernel/time/time.o`, read in place.
The existing instruction pass lowers its empty inline assembly before checked
linking. Ordinary LLVM optimization reduces both normalization loops to
arithmetic; the [actual emitted source](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/source-shape.csv) has
no loop or source loop cap. Version two uses ordinary O3 on the same source.
No replacement algorithm, source guard, guessed input bound or native fallback
is substituted.

Each version is one component object with source and diagnostic members as
subprograms. Binding uses actual BTF FUNC **57783**, prototype **23604**.
The source type is native BTF **60060**, sixteen bytes, with unchanged layout.
Its [write tables](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/writer-fields.csv) permit exactly eight bytes
at offset zero and eight at offset eight. The compiled C loader supplies that
authority before verification; it does not grant the wrapper a union of other
functions' fields. All seven preceding source modules and fourteen authority
tables remain [byte-identical](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/source-regression.csv).

The product C manager adds an eighth owned registration journal and selects
it for requests to this group. Existing verified C loading, publication,
quiescent waits and inverse operations are unchanged. C++ transports requests
and drives syscalls; Python orchestrates tools, guests and reports. There is
no new native replacement policy, compiler rule, verifier condition, native-set
registration or KOperation.

The [actual roots](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/timestamp-programs.csv) have **337/335 BPF
slots**, four functions and **1,846/1,842 JIT bytes**. They process
**5,683/5,681** verifier instructions; the manager processes **2,967**, and the
native observer **166**, all under the unchanged **1,000,000** limit.

## In-flight calls and completed state

The workload uses ramfs, whose timestamp setter reaches the original
normalizer. The guest opens a retained file before publication. Eight children,
forked before threads, update separate ramfs files on CPU 1. The publisher runs
on CPU 0 and the observer on CPU 2. The observer releases the old call only
after both the group and its actual binding are UPDATING. The existing reused
SIGRTMAX diagnostic bit is explicitly consumed before the next trial.

All [eight histories](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/timestamp-trials.csv) keep the old version
before and after the source call, advance epochs one through nine and preserve
all seven other journals. All [release records](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/timestamp-gates.csv)
observe the explicit signal without loop expiry. BusyBox updates a real ramfs
file through each active version, and all nine command outputs match native,
including the phase after removal. The preceding groups retain their own held
calls, partial-publication reversals and eventfs lifetime differential.

The two compiled versions conserve **23,327 entered/completed calls**, including
**21,176 labeled BusyBox calls** and eight held calls. Every actual output
tuple matches normalization of that invocation's input. The
[input classes](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/timestamp-kinds.csv) contain **72 signed-borrow,
23,247 normal and eight positive-carry** calls across compiled versions; each
version handles all three classes. The separate native observer checks
**23,141 calls**, including 65 borrow and eight carry inputs, with zero bad
fields. Clock values, timestamp fast paths and management work differ across
boots, so these total invocation counts are not equated. The differential
checks each actual tuple against its own input and compares deterministic
filesystem results across guests. The generic CSV's `zero` column is the
wrapper's void-completion convention, not a source return value.

Each epoch tests four exact atime/mtime pairs, including nanoseconds zero,
one and 999,999,999 and seconds beyond 2038. Two invalid nanosecond values must
return EINVAL and preserve atime, mtime and ctime. All
[48 cases](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/timestamp-cases.csv) match native. Retained device/inode
identity is compared within each boot. Guest-only realtime changes and a raw
time-offset syscall exercise borrow and carry; supported monotonic reads stay
ordered and normalized. Unsupported coarse-clock reads return EINVAL without
changing the output, and libc's unavailable clock-adjustment route returns
ENOSYS in both guests.

The entry inverse reaches ABSENT at epoch ten, preserves seven journals,
leaves both retired counters stopped, and
[preserves completed inode timestamps](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/timestamp-removal.csv).
It then closes the program descriptors. Removing a binding does not undo
completed writes or guest clock adjustments. The source itself registers no
callbacks, timers or work; this is entry-ledger coverage, not automatic source
effect discovery or physical code reclamation.

## Counterexamples retained and repaired

The [five-attempt history](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/run-history.csv) preserves four stops:

- Run01 refuses incompatible compiled targets before KVM. Applying the
  existing assembly/target stage to the entry adapter retains the linker's
  prototype and target checks.
- Native run02 returns EINVAL for `CLOCK_MONOTONIC_COARSE`; this image has
  `CONFIG_POSIX_TIMERS=n`. The final test retains that refusal and checks the
  supported monotonic clock.
- Run03 admits both roots but misses the held call. Tmpfs declares FS_MGTIME
  and bypasses this normalizer through its multi-grained setter. The final
  workload uses ramfs's actual Linux path. The failed counter assertion is
  not a verifier rejection or a timestamp switching result.
- Native run04 returns ENOSYS through libc `adjtimex()`. Disassembly shows a
  call to `clock_adjtime`, syscall 305. The final controller preserves that
  refusal and uses the implemented raw `adjtimex`, syscall 159, for its offset.

All **70 executable ELF sections across sixteen objects** remain
[byte-identical to run03](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/controller-repair-code.csv): the later
repairs change the workload/controller, not admitted source code. Existing
lessons on target ordering, configured interfaces and forced state coverage
are updated rather than adding another rule or lesson file.

## Timing and limits

[Measured switching](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/timings.csv) has median **374.204 ms** over
eight updates; removal takes **355.082 ms**. These include deliberate holds,
transport and grace periods. Batches of six file cases plus clock operations
measure median **462.850 us native / 452.265 us compiled**, with substantial
spread. Counters, checked reads, field validation and syscall work remain in
the measured path. This does not isolate ordinary-call cost or establish zero
overhead or near-native performance. Ordinary source calls read no publication
journal or symbol lookup table.

Successful raw output is compressed under
`results/rt-busybox-timestamp-20261015-05/`; failed attempts `-01` through `-04`
retain their raw evidence. The fresh preceding pair is
`results/rt-timestamp-regression-20261015-01/`. The final and regression pairs
complete all four guests using real KVM, four vCPUs and 1,024 MiB each.
[Execution records](../../../archive/experiments/rt-component-runtime/native-entry/timestamp-data/execution.csv) identify image SHA-256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`:
retained L1 Linux 7.1.8, generic pin `afcb9745d`, LLVM/LLD 18.1.3, with the
recorded typed-store/global-contract extensions and entry substrate. This is
**not unmodified stock Linux or the latest WK checker image**.

No whole-image batch or new RT build tree is created. The active L1 input is
reused in place; raw work is compressed and expanded duplicates are removed
after publication. Signed integer endpoints and all possible callers are not
exhaustively tested. Source layouts stay unchanged. Complete live user/alias
closure, source effect discovery, joint all-user migration and rollback,
arbitrary saved frames, independent replacement of the runtime's dependencies
and physical reclamation remain open.
