# BusyBox component publication returns between entries

The compiled C runtime now retains a compatible component update across
separate invocations. Four components containing thirteen original Linux
entries pass **323 current checks** in separate native and compiled KVM
runs. Thirty-two switches commit, 24 failed updates recover, and all 116
BusyBox workloads between entry publications match the native output.
[Checks](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/checks-summary.csv), [actual runtime requests](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/requests.csv)
and [transaction dispositions](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/transactions.csv) retain the results.
This adds runtime re-entry, with no additional original function or WK admission.

## Runtime change

The preceding eight-entry update spends several seconds in one request while
L1 synchronously replaces and drains each entry. The new product API permits
its cold owner to return between those entries. `update_begin` validates the
whole registration set, copies the old and prepared program descriptors into
its own journal, and assigns a fresh transaction token. `update_step` publishes
one retained target, waits for its predecessor's calls, and advances the saved
prefix. It returns 1 while entries remain and 0 after committing the group
epoch. A failure preserves RECOVERY, its error and the exact completed prefix.
Token-bound recovery reverses that prefix using the existing compiled inverses.
The previous synchronous API drives the same steps and recovery.

The token advances on every successful begin, including transactions that
abort. The group epoch advances only on complete publication. This distinction
prevents a delayed step or recovery from acting on a retry at the same epoch.
Checks precede changes. One serialized cold owner retains every old/new
program descriptor through commit or recovery. Reusing or closing these
prepared descriptors while a transaction is outstanding is outside this API's
ownership contract. Recovery can still reverse several entries in one request;
an individual L1 grace period remains synchronous and has no wall-time bound.

The journal grows 248 to 288 bytes for the token and eight saved targets.
All four journals are constructed fresh with the same compiled C definition
and actual BTF; this does not migrate an already running runtime journal.
The optional stepped test request adds an explicit 64-bit token. Preceding
modes keep their request layout and synchronous entry point.

C++ transports requests and observes the real journals; all validation,
publication, recovery, cursor and epoch changes execute in verified compiled C.
It records operations 15/16/17 individually. Existing operation-6 rows in the
stepped mode summarize the driver's complete transaction, rather than claiming
that a synchronous operation-6 request was submitted in that mode.

## KVM results

The [508 actual compiled invocations](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/requests.csv) comprise
56 successful begins, eight stale-epoch begins, 56 busy-begin refusals,
172 attempted entry steps, 136 delayed-step/completed-step/recovery-state
step refusals, and 80 recovery requests. More directly, the
[248 byte-preserving controls](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/controls.csv) include 112 stale
step/recovery refusals and 136 incompatible-state refusals. The successful
steps publish 148 entries: 116 return with a retained prefix and 32 commit.
Twenty-four failed steps retain RECOVERY and all 24 recover without advancing
the group epoch. Every transaction has one recorded commit or rollback.

[Eight prefix failures](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/prefixes.csv) deliberately submit an
already admitted program with the wrong native entry type at each index,
zero through seven. Earlier entries have actually changed before later
failures. Compiled recovery restores all predecessor targets. The existing
primary/filesystem partial failures add sixteen reversals. Twenty-four later
begins retry the same group epoch with a different token; the saved previous
token refuses before any byte changes.

After begin, the controller overwrites the caller's target array with zeros.
Steps continue from the journal's copied descriptors. Each successful
non-final step returns to userspace, where BusyBox creates, copies, compares,
reads and removes a real file before the next invocation. All
[116 outputs](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/workloads.csv) equal the same workload in the
separate native guest. This exercises requests surviving input-storage reuse
and live source calls between compatible partial publications.

The preceding 230 checks run on this same pair: actual Linux file, type,
exec, mapping, allocator and process-wait results; 1,024 scalar replay matches;
thirty-two held switches; sixteen existing partial reversals; independent
journals and epochs; and synchronous removal with no retired calls afterward.
The eight wait gates now wait for the entry binding's UPDATING state as well
as the reserved group state before explicit release. All retain whole-call
version markers and finish without gate expiry. The component algorithms,
source write tables and Linux locking/lifetime discipline remain unchanged.

[Source comparisons](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/source-regression.csv) retain identical
selected modules and all eight field-authority tables. All eight objects'
[executable sections](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/ordinary-code.csv) are byte-identical to
the preceding wait run. Full ELF bytes differ; executable-section equality
does not claim identical metadata, loaded addresses or machine timing.
No ordinary component call gains a runtime lookup, counter or journal check
from this change. Existing diagnostic instrumentation still affects total
ordinary-call measurements, so zero total overhead is not established.

## Timings and verifier

[Per-request timings](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/timings.csv) include transport and L1 work.
Successful begin medians are 21–27 microseconds across the four groups.
Single-entry publication medians are 449.900 ms for the primary group,
451.446 ms for filesystem, 457.321 ms for allocator and 431.790 ms for wait.
The primary maximum is 500.779 ms in this finite run; recovery can take
3,146.302 ms for a long prefix. These are observations, not latency bounds.
The entire eight-entry switch still has a 3,649.408 ms median; the benefit is
returning between roots, not a demonstrated reduction in total drain time.
[Wait switch and ordinary workload measurements](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/prior-timings.csv)
retain their own scopes. No performance improvement over the preceding run
is inferred from different workload/scheduling samples.

The real manager verifies at **4,964 processed instructions** under the
unchanged 1,000,000 limit. The unchanged component programs also load and
execute. Two [failed KVM preparations](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/verifier-failures.csv)
remain: attempt 01 rejects the wrapper's nullable journal dereference after
1,000 instructions; attempt 02 rejects a three-call 624-byte combined stack
after 6,144. The wrapper now validates its own journal pointer. Keeping the
step as a C subprogram prevents its syscall argument structure from remaining
in the wrapper frame while recovery uses another frame. Calls and all checks
remain visible; neither verifier semantics nor limits change.

## Scope and raw evidence

The fresh preceding synchronous mode also passes **230 current checks** in
`results/rt-stepped-wait-regression-20261014-01/`, including all four groups,
32 held switches and the original request layout. Its four check tables and
four timing tables are retained with the `regression-` prefix. The completed
new run is `results/rt-stepped-publication-20261014-03/`;
failed native/compiled pairs are `-01/` and `-02/` under the same prefix.
[Run history](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/run-history.csv) records their distinct outcomes.
All retain compressed raw output and work archives. Attempt 01's controller
header was edited during preparation; it earns no compiled execution credit,
and final attempt 03 captures the complete tested sources before building.
The native guest's original Linux bodies run separately from replacement
execution. Saved 119 filesystem and 130 rseq checks in nested prior tables
are historical evidence, not freshly executed checks.

[Execution identity](../../../archive/experiments/rt-component-runtime/native-entry/stepped-data/execution.csv) retains four vCPUs, 1 GiB,
LLVM/Clang/LLD 18.1.3 and Linux 7.1.8 #6, bzImage SHA-256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
The retained L1 source is `afcb9745d94aecc2c106f8908342d2ff27172d3b`, with
existing generic verifier extensions and the typed synchronous tracing
substrate. It is not an unmodified stock kernel or WK's current image.
No kernel change, compiler rule, native registration, KOperation or whole-image
batch is added. Matching original source units are read in place. No canonical
IR, BTF or image is copied, and no new RT build tree is retained.

These are compatible, independent code-only roots. A partial prefix may
execute beside predecessor roots while the update is paused. Changed shared
policy, cross-component dependency cycles and layouts still require complete
user closure and joint publication. Full ELF/BTF preparation in compiled code,
source registration idiom ledgers, all-user layout migration, arbitrary saved
source continuations and physical code/storage reclamation remain open.
